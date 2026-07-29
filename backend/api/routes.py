import json
import logging
import os
import shutil
import traceback
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.models import (
    DraftGRRequest,
    DraftGRResponse,
    FinalizeGRRequest,
    FinalizeGRResponse
)
from llm.draft_pipeline import DraftPipeline
from llm.generate import generate_draft, generate_answer
from llm.pdf_generator import generate_gr_pdf
from preprocess import create_chunks
from rag.ingest import collection, get_gemini_embedding
from rag.retrieve import retrieve

logger = logging.getLogger("APIRoutes")
router = APIRouter()

PDF_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "pdfs")
FINALIZED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "finalized_grs")


class GenerateRequest(BaseModel):
    query: str
    # Only used when the query routes to draft generation. Accepts
    # "English" or "Marathi" (case-insensitive); anything else or
    # missing falls back to English inside generate_draft().
    language: Optional[str] = "English"


# ---------------------------------
# Response Models (Q&A)
# ---------------------------------
class Citation(BaseModel):
    department: str = "Unknown"
    document: str = "Unknown"
    date: str = "Unknown"
    chunk_number: str = ""
    pdf_url: str


class SupportingClause(BaseModel):
    document: str
    clauses: list[str] = []


class GenerateResponse(BaseModel):
    type: str
    response: str
    draft: dict
    citations: list[Citation] = []
    summary: Optional[str] = None
    supporting_clauses: list[SupportingClause] = []
    answer_found: Optional[bool] = None
    metadata: dict
    warnings: list[str] = []


# ---------------------------------
# Helper Utilities
# ---------------------------------
def detect_response_type(query: str):
    query = query.lower()
    if any(word in query for word in ["compare", "comparison", "difference", "versus", "vs"]):
        return "comparison"
    if any(word in query for word in ["conflict", "contradiction", "inconsistent", "issue"]):
        return "conflict"
    if any(word in query for word in ["draft", "create", "prepare", "generate"]):
        return "draft"
    return "summary"


def build_pdf_url(department: str, document: str) -> str:
    department = department or "Unknown"
    document = document or ""
    if department == "Unknown" or not department:
        return f"/pdfs/{quote(document)}"
    return f"/pdfs/{quote(department)}/{quote(document)}"


def attach_pdf_urls(citations: list) -> list:
    enriched = []
    for citation in citations:
        citation = dict(citation)
        citation["pdf_url"] = build_pdf_url(
            citation.get("department", ""),
            citation.get("document", "")
        )
        enriched.append(citation)
    return enriched


def create_response_text(result: dict, response_type: str) -> str:
    if not isinstance(result, dict):
        return str(result)
    if response_type == "draft":
        return result.get("main_content", "Response generated successfully.")
    return result.get("answer", "Response generated successfully.")


# ---------------------------------
# Q&A Endpoint (/generate)
# ---------------------------------
@router.post("/generate", response_model=GenerateResponse)
def generate(request: GenerateRequest):
    try:
        print("\n========== STEP 1 ==========")
        print("Query:", request.query)

        chunks = retrieve(request.query)

        print("\n========== STEP 2 ==========")
        print("Retrieved Chunks:", json.dumps(chunks, indent=4, ensure_ascii=False))

        response_type = detect_response_type(request.query)
        warnings = []

        if response_type == "draft":
            result = generate_draft(
                query=request.query,
                retrieved_chunks=chunks,
                language=request.language
            )
            citations = result.get("references", []) if isinstance(result, dict) else []
            summary = None
            supporting_clauses = []
            answer_found = None
        else:
            if response_type == "conflict":
                warnings.append("Conflict detection is not yet implemented; showing a standard answer instead.")

            result = generate_answer(
                query=request.query,
                retrieved_chunks=chunks
            )
            citations = result.get("relevant_grs", []) if isinstance(result, dict) else []
            summary = result.get("summary") if isinstance(result, dict) else None
            supporting_clauses = result.get("supporting_clauses", []) if isinstance(result, dict) else []
            answer_found = result.get("answer_found") if isinstance(result, dict) else None

        print(f"\n========== STEP 3 ({response_type}) ==========")
        print("Generated Result:", result)

        citations = attach_pdf_urls(citations)
        metadata = {
            "documents_retrieved": len(chunks),
            "chunks_used": len(chunks)
        }

        return {
            "type": response_type,
            "response": create_response_text(result, response_type),
            "draft": result,
            "citations": citations,
            "summary": summary,
            "supporting_clauses": supporting_clauses,
            "answer_found": answer_found,
            "metadata": metadata,
            "warnings": warnings
        }

    except Exception as e:
        print("\n========== ERROR ==========")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ====================================================
# PHASE 4: DRAFT GOVERNMENT RESOLUTION ENDPOINTS
# ====================================================

@router.post("/draft-gr", response_model=DraftGRResponse)
def create_draft_gr(request: DraftGRRequest):
    """
    POST /draft-gr
    Accepts the 6-step drafting form, validates user input, executes single Gemini
    translation (if Marathi), applies deterministic Python logic for dates, numbers,
    departments & officer names, formats the structured JSON response, and generates
    the downloadable Gazette PDF.
    """
    try:
        logger.info("POST /draft-gr endpoint called.")
        drafts_pdf_dir = os.path.join(PDF_DIR, "drafts")
        os.makedirs(drafts_pdf_dir, exist_ok=True)

        structured_draft, pdf_filename, meta = DraftPipeline.process_draft(request, drafts_pdf_dir)
        draft_id = structured_draft["metadata"]["draft_id"]

        pdf_url = f"/pdfs/drafts/{pdf_filename}"

        return {
            "draft_id": draft_id,
            "structured_draft": structured_draft,
            "pdf_url": pdf_url,
            "metadata": meta,
            "warnings": []
        }

    except Exception as e:
        logger.error(f"Error processing /draft-gr: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/draft-gr/finalize", response_model=FinalizeGRResponse)
def finalize_draft_gr(request: FinalizeGRRequest):
    """
    POST /draft-gr/finalize
    Stores approved Government Resolution, generates/saves the final Gazette PDF,
    reuses existing chunking & embedding pipeline, inserts chunks into ChromaDB,
    making the finalized GR immediately searchable by the AI Assistant.
    """
    try:
        logger.info("POST /draft-gr/finalize endpoint called.")
        structured_draft = request.structured_draft
        meta = structured_draft.get("metadata", {})
        draft_id = request.draft_id or meta.get("draft_id", "finalized_gr")
        gr_id = f"GR_{draft_id}"

        dept = meta.get("department", "General Administration")
        gr_date = meta.get("gazette_date", "Unknown")
        language = meta.get("language", "English")
        doc_filename = f"{gr_id}.pdf"

        # Save Final JSON to disk/db
        os.makedirs(FINALIZED_DIR, exist_ok=True)
        final_json_path = os.path.join(FINALIZED_DIR, f"{gr_id}.json")
        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(structured_draft, f, ensure_ascii=False, indent=4)
        logger.info(f"Finalized GR JSON saved at {final_json_path}")

        # Save Final PDF to static PDF directory
        dept_pdf_dir = os.path.join(PDF_DIR, dept)
        os.makedirs(dept_pdf_dir, exist_ok=True)
        final_pdf_path = os.path.join(dept_pdf_dir, doc_filename)

        full_doc_text = structured_draft.get("full_content", "")
        is_marathi = str(language).strip().lower() in ("mr", "marathi", "मराठी")

        generate_gr_pdf(full_doc_text, final_pdf_path, is_marathi=is_marathi)
        logger.info(f"Finalized GR PDF saved at {final_pdf_path}")

        pdf_url = build_pdf_url(dept, doc_filename)

        # REUSE Existing Chunking Pipeline (preprocess.py create_chunks)
        chunks = create_chunks(full_doc_text)
        logger.info(f"Generated {len(chunks)} chunk(s) using existing chunking pipeline.")

        # REUSE Existing Embedding Pipeline (rag/ingest.py get_gemini_embedding & collection.upsert)
        batch_ids = []
        batch_docs = []
        batch_embeddings = []
        batch_metadatas = []

        for i, chunk_text in enumerate(chunks, start=1):
            chunk_id = f"{gr_id}_chunk_{i}"
            embedding = get_gemini_embedding(chunk_text)

            batch_ids.append(chunk_id)
            batch_docs.append(chunk_text)
            batch_embeddings.append(embedding)
            batch_metadatas.append({
                "document": doc_filename,
                "department": dept,
                "language": language,
                "date": gr_date,
                "chunk_number": i,
                "source": final_pdf_path
            })

        # Insert into ChromaDB collection
        collection.upsert(
            ids=batch_ids,
            documents=batch_docs,
            embeddings=batch_embeddings,
            metadatas=batch_metadatas
        )
        logger.info(f"Successfully inserted {len(batch_ids)} chunk(s) into ChromaDB collection 'maharashtra_grs'.")

        return {
            "gr_id": gr_id,
            "status": "finalized",
            "message": "Government Resolution finalized and ingested into ChromaDB successfully.",
            "chunks_ingested": len(chunks),
            "pdf_url": pdf_url
        }

    except Exception as e:
        logger.error(f"Error in /draft-gr/finalize: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
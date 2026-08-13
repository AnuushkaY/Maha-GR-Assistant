import json
import logging
import os
import re
import shutil
import traceback
import uuid
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from api.models import (
    DraftGRRequest,
    DraftGRResponse,
    FinalizeGRRequest,
    FinalizeGRResponse,
    ResolveConflictRequest,
    ResolveConflictResponse,
    UploadGRRequest
)
from llm.draft_pipeline import DraftPipeline
from llm.generate import generate_draft, generate_answer
from llm.pdf_generator import generate_gr_pdf, _generate_pdf_playwright
from preprocess import create_chunks
from rag.ingest import collection, get_gemini_embedding
from rag.retrieve import retrieve
from rag.conflict_retrieve import retrieve_conflict_candidates
from llm.conflict_engine import analyze_conflicts
from storage.draft_session import DraftSessionManager, STATE_DRAFT, STATE_CONFLICT_PENDING, STATE_FINALIZED, STATE_REJECTED
from storage.gr_registry import GRRegistry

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
    supporting_clauses: list[str] = []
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


def find_pdf_relative_path(department: str, document: str) -> str:
    doc_name = (document or "").strip()
    dept_name = (department or "").strip()

    if not doc_name:
        return ""

    if dept_name and dept_name != "Unknown" and os.path.isfile(os.path.join(PDF_DIR, dept_name, doc_name)):
        return f"{quote(dept_name)}/{quote(doc_name)}"

    if os.path.isfile(os.path.join(PDF_DIR, doc_name)):
        return quote(doc_name)

    for root, _, files in os.walk(PDF_DIR):
        for f in files:
            if f.lower() == doc_name.lower():
                rel = os.path.relpath(os.path.join(root, f), PDF_DIR)
                rel_parts = rel.replace("\\", "/").split("/")
                return "/".join(quote(p) for p in rel_parts)

    if dept_name and dept_name != "Unknown":
        return f"{quote(dept_name)}/{quote(doc_name)}"
    return quote(doc_name)


def build_pdf_url(department: str, document: str) -> str:
    rel_path = find_pdf_relative_path(department, document)
    return f"/pdfs/{rel_path}"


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

    except HTTPException:
        raise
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
    Accepts the drafting form, generates structured JSON, runs conflict detection,
    and stores the JSON draft session. Does not generate temporary PDF.
    """
    try:
        logger.info("POST /draft-gr endpoint called.")

        structured_draft, meta, draft_warnings = DraftPipeline.process_draft(request)
        draft_id = structured_draft["metadata"]["draft_id"]
        
        # 1. Create Draft Session
        session = DraftSessionManager.create_session(draft_id, structured_draft)
        
        # 2. Retrieve Conflict Candidates
        candidates = retrieve_conflict_candidates(structured_draft["title"])
        
        # 3. Analyze Conflicts
        conflict_report = analyze_conflicts(structured_draft["full_content"], candidates)
        
        # 4. Update Session
        session["conflict_report"] = conflict_report
        session["workflow"] = STATE_CONFLICT_PENDING if conflict_report.get("has_conflicts") else STATE_DRAFT
        DraftSessionManager.save_session(draft_id, session)

        return {
            "draft_id": draft_id,
            "structured_draft": structured_draft,
            "pdf_url": None,
            "metadata": meta,
            "conflict_report": conflict_report,
            "warnings": draft_warnings
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing /draft-gr: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/draft-gr/finalize", response_model=FinalizeGRResponse)
def finalize_draft_gr(request: FinalizeGRRequest):
    """
    POST /draft-gr/finalize
    Stores approved Government Resolution, generates final Gazette PDF,
    updates registry, and inserts chunks into ChromaDB with ACTIVE status.
    """
    try:
        logger.info("POST /draft-gr/finalize endpoint called.")
        
        draft_id = request.draft_id
        session = DraftSessionManager.get_session(draft_id) if draft_id else None
        
        structured_draft = request.structured_draft
        meta = structured_draft.get("metadata", {})
        final_draft_id = draft_id or meta.get("draft_id", "finalized_gr")
        gr_id = f"GR_{final_draft_id}"

        dept = meta.get("department", "General Administration")
        gr_date = meta.get("gazette_date", "Unknown")
        language = meta.get("language", "English")
        doc_filename = f"{gr_id}.pdf"

        # Save Final JSON
        os.makedirs(FINALIZED_DIR, exist_ok=True)
        final_json_path = os.path.join(FINALIZED_DIR, f"{gr_id}.json")
        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(structured_draft, f, ensure_ascii=False, indent=4)

        # Generate Official PDF
        dept_pdf_dir = os.path.join(PDF_DIR, dept)
        os.makedirs(dept_pdf_dir, exist_ok=True)
        final_pdf_path = os.path.join(dept_pdf_dir, doc_filename)

        full_doc_text = structured_draft.get("full_content", "")
        html_doc_text = structured_draft.get("html_content", "")
        is_marathi = str(language).strip().lower() in ("mr", "marathi", "मराठी")

        if html_doc_text:
            success = _generate_pdf_playwright(html_doc_text, final_pdf_path, gr_ref_number=meta.get("gr_ref_number", "Government Resolution"), is_marathi=is_marathi)
            if not success:
                generate_gr_pdf(full_doc_text, final_pdf_path, is_marathi=is_marathi, metadata=meta)
        else:
            generate_gr_pdf(full_doc_text, final_pdf_path, is_marathi=is_marathi, metadata=meta)
        pdf_url = build_pdf_url(dept, doc_filename)

        # Chunk & Embed with status=ACTIVE
        if not full_doc_text or not str(full_doc_text).strip():
            raise HTTPException(status_code=400, detail="Draft content is empty. Cannot finalize and ingest an empty document.")

        chunks = create_chunks(full_doc_text)
        if not chunks:
            raise HTTPException(status_code=400, detail="Failed to create chunks from the draft content. Ingestion aborted.")

        batch_ids, batch_docs, batch_embeddings, batch_metadatas = [], [], [], []

        for i, chunk_text in enumerate(chunks, start=1):
            if not chunk_text or not str(chunk_text).strip():
                continue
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
                "source": final_pdf_path,
                "status": "ACTIVE"
            })

        if not batch_embeddings:
            raise HTTPException(status_code=400, detail="Expected Embeddings to be non-empty list or numpy array, got []. No valid text chunks to embed.")

        collection.upsert(
            ids=batch_ids,
            documents=batch_docs,
            embeddings=batch_embeddings,
            metadatas=batch_metadatas
        )
        
        # Register in GR Registry
        # Check if session has a deprecated GR
        supersedes = None
        if session and session.get("resolution") == "DEPRECATE_EXISTING":
            supersedes = session.get("deprecated_gr_id")
            if supersedes:
                GRRegistry.deprecate_gr(supersedes, gr_id)
                
        GRRegistry.register_gr(
            gr_id=gr_id,
            department=dept,
            date=gr_date,
            pdf_path=final_pdf_path,
            json_path=final_json_path,
            supersedes=supersedes
        )
        
        if draft_id:
            DraftSessionManager.update_state(draft_id, STATE_FINALIZED)

        return {
            "gr_id": gr_id,
            "status": "finalized",
            "message": "Government Resolution finalized and ingested.",
            "chunks_ingested": len(chunks),
            "pdf_url": pdf_url
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in /draft-gr/finalize: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# ====================================================
# PHASE 6: CONFLICT DETECTION & RESOLUTION ENDPOINTS
# ====================================================

@router.get("/draft/{draft_id}")
def get_draft_session(draft_id: str):
    session = DraftSessionManager.get_session(draft_id)
    if not session:
        raise HTTPException(status_code=404, detail="Draft not found")
    return session

@router.post("/conflict/resolve", response_model=ResolveConflictResponse)
def resolve_conflict(request: ResolveConflictRequest):
    session = DraftSessionManager.get_session(request.draft_id)
    if not session:
        raise HTTPException(status_code=404, detail="Draft not found")
        
    option = request.resolution_option
    
    if option == "DEPRECATE_EXISTING":
        session["resolution"] = "DEPRECATE_EXISTING"
        session["deprecated_gr_id"] = request.existing_gr_id
        session["workflow"] = STATE_DRAFT
    elif option == "EDIT_DRAFT":
        session["workflow"] = STATE_DRAFT
    elif option == "REJECT_UPLOAD":
        session["workflow"] = STATE_REJECTED
    else:
        raise HTTPException(status_code=400, detail="Invalid resolution option")
        
    DraftSessionManager.save_session(request.draft_id, session)
    
    return {
        "draft_id": request.draft_id,
        "workflow_state": session["workflow"],
        "message": f"Conflict resolved using option: {option}"
    }

@router.post("/conflict/rerun")
def rerun_conflict_detection(request: FinalizeGRRequest):
    """
    Reruns conflict detection for an edited draft.
    """
    draft_id = request.draft_id
    session = DraftSessionManager.get_session(draft_id)
    if not session:
        raise HTTPException(status_code=404, detail="Draft not found")
        
    structured_draft = request.structured_draft
    
    # Retrieve & Analyze
    candidates = retrieve_conflict_candidates(structured_draft.get("title", ""))
    conflict_report = analyze_conflicts(structured_draft.get("full_content", ""), candidates)
    
    session["structured_draft"] = structured_draft
    session["conflict_report"] = conflict_report
    session["workflow"] = STATE_CONFLICT_PENDING if conflict_report.get("has_conflicts") else STATE_DRAFT
    session["revision"] = session.get("revision", 1) + 1
    
    DraftSessionManager.save_session(draft_id, session)
    
    return session


@router.post("/conflict/upload")
def upload_gr_conflict(request: UploadGRRequest):
    """
    Simulates uploading a GR PDF and running conflict detection.
    For this phase, we accept the metadata and extract/simulate the full_content.
    """
    draft_id = f"upload_{uuid.uuid4().hex[:10]}"
    
    # In a real scenario, this endpoint would receive a fastapi.UploadFile
    # extract the text, and populate full_content.
    # For now, we simulate the normalized output.
    full_content = f"Government of Maharashtra\nDepartment: {request.department}\nGR Reference: {request.gr_ref_number}\nSubject: {request.subject}\nDate: {request.gazette_date}\n\nThis is an uploaded document."
    
    structured_draft = {
        "metadata": {
            "draft_id": draft_id,
            "department": request.department,
            "gr_ref_number": request.gr_ref_number,
            "gazette_date": request.gazette_date,
            "language": "English",
            "source": "upload"
        },
        "title": request.subject,
        "full_content": full_content
    }
    
    # 1. Create Draft Session
    session = DraftSessionManager.create_session(draft_id, structured_draft)
    
    # 2. Retrieve Conflict Candidates
    candidates = retrieve_conflict_candidates(structured_draft["title"])
    
    # 3. Analyze Conflicts
    conflict_report = analyze_conflicts(structured_draft["full_content"], candidates)
    
    # 4. Update Session
    session["conflict_report"] = conflict_report
    session["workflow"] = STATE_CONFLICT_PENDING if conflict_report.get("has_conflicts") else STATE_DRAFT
    DraftSessionManager.save_session(draft_id, session)
    
    return {
        "draft_id": draft_id,
        "structured_draft": structured_draft,
        "conflict_report": conflict_report,
        "workflow_state": session["workflow"]
    }


# ====================================================
# DYNAMIC DEPARTMENT-FILTERED GR RETRIEVAL ENDPOINTS
# ====================================================

def normalize_dept(dept_str: str) -> str:
    if not dept_str:
        return "unknown"
    s = dept_str.lower().replace("&", "and").replace(",", "").replace("-", " ")
    if "electron" in s or "it" in s or "ai" in s or "इलेक्ट्रॉनिक" in s:
        return "electronics"
    if "skill" in s or "vocational" in s or "employment" in s or "कौशल्य" in s:
        return "skill"
    if "higher" in s or "technical" in s or "उच्च" in s:
        return "higher"
    if "energy" in s or "ऊर्जा" in s or "ऊजा" in s:
        return "energy"
    if "agri" in s or "कृषि" in s or "कृषी" in s:
        return "agriculture"
    if "law" in s or "judic" in s or "justice" in s or "विधी" in s:
        return "law"
    if "school" in s or "शालेय" in s:
        return "school"
    if "finance" in s or "वित्त" in s:
        return "finance"
    if "admin" in s or "सामान्य" in s:
        return "admin"
    if "health" in s or "आरोग्य" in s:
        return "health"
    return s.strip()


def get_all_indexed_gr_records() -> list[dict]:
    records_by_doc = {}

    all_chunks_path = os.path.join(os.path.dirname(__file__), "..", "data", "chunks", "all_chunks.json")
    if os.path.exists(all_chunks_path):
        try:
            with open(all_chunks_path, "r", encoding="utf-8") as f:
                chunks = json.load(f)

            for chunk in chunks:
                meta = chunk.get("metadata", {})
                doc_name = meta.get("document")
                if not doc_name or doc_name in records_by_doc:
                    continue

                dept = meta.get("department", "Unknown")
                gr_date = meta.get("date", "Unknown")
                text = chunk.get("text", "").strip()

                # Extract extracted preamble text if available for summary
                lines = [l.strip() for l in text.splitlines() if l.strip()]
                extracted_title = ""
                if lines:
                    for line in lines[:5]:
                        if len(line) > 10 and "महाराष्ट्र शासन" not in line and "GOVERNMENT" not in line:
                            extracted_title = line
                            break

                records_by_doc[doc_name] = {
                    "gr_id": f"GR_{doc_name.split('.')[0]}",
                    "document": doc_name,
                    "subject": doc_name,
                    "department": dept,
                    "gr_ref_number": doc_name,
                    "date": gr_date,
                    "pdf_url": build_pdf_url(dept, doc_name),
                    "summary": extracted_title or f"Government Resolution under {dept} ({gr_date}).",
                    "status": "ACTIVE"
                }
        except Exception as e:
            logger.error(f"Error reading all_chunks.json: {e}")

    try:
        registered = GRRegistry._load_registry()
        for reg in registered:
            doc_name = f"{reg['gr_id']}.pdf"
            if doc_name not in records_by_doc:
                reg_dept = reg.get("department", "Unknown")
                records_by_doc[doc_name] = {
                    "gr_id": reg["gr_id"],
                    "document": doc_name,
                    "subject": doc_name,
                    "department": reg_dept,
                    "gr_ref_number": doc_name,
                    "date": reg.get("date", "Unknown"),
                    "pdf_url": build_pdf_url(reg_dept, doc_name),
                    "summary": f"Finalized official Government Resolution registered under {reg_dept}.",
                    "status": reg.get("status", "ACTIVE")
                }
    except Exception as e:
        logger.error(f"Error reading GRRegistry: {e}")

    return list(records_by_doc.values())


@router.get("/departments")
def get_departments():
    records = get_all_indexed_gr_records()
    dept_map = {}

    for rec in records:
        dept = rec.get("department", "Unknown")
        if dept not in dept_map:
            dept_map[dept] = {
                "id": dept,
                "name": dept,
                "count": 0,
                "latestDate": rec.get("date", "Unknown"),
                "grs": []
            }
        dept_map[dept]["count"] += 1
        dept_map[dept]["grs"].append(rec)

    return list(dept_map.values())


@router.get("/grs/department/{dept_name}")
def get_grs_by_department(dept_name: str):
    target_key = normalize_dept(dept_name)
    all_records = get_all_indexed_gr_records()
    results = []

    for rec in all_records:
        rec_dept = rec.get("department", "")
        rec_key = normalize_dept(rec_dept)
        if rec_key == target_key or target_key in rec_key or rec_key in target_key:
            results.append(rec)

    return {
        "department": dept_name,
        "count": len(results),
        "grs": results
    }

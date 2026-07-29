from urllib.parse import quote
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import traceback
import json

from llm.generate import generate_draft, generate_answer
from rag.retrieve import retrieve

router = APIRouter()


class GenerateRequest(BaseModel):
    query: str
    # Only used when the query routes to draft generation. Accepts
    # "English" or "Marathi" (case-insensitive); anything else or
    # missing falls back to English inside generate_draft().
    language: Optional[str] = "English"


# ---------------------------------
# Response Models
# (these define the exact contract exposed at /docs and /openapi.json
# for the frontend team - if a field is added/removed here, it shows
# up immediately in the auto-generated API schema)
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
    # "summary" | "draft" | "comparison" (comparison currently
    # falls back to the same handling as "summary")
    type: str

    # Always a plain-text answer, safe to render directly in chat.
    # For type="draft" this is the drafted GR's main_content.
    # For any other type this is the direct answer to the question.
    response: str

    # Full structured result from the LLM call. Shape depends on `type`:
    # - type="draft"  -> {title, background, objectives, main_content,
    #                     financial_details, references, assumptions}
    # - otherwise     -> {answer_found, answer, relevant_grs,
    #                     supporting_clauses, summary}
    # See API_CONTRACT.md for full field-by-field details.
    draft: dict

    # One entry per distinct Government Resolution used in the answer.
    # pdf_url is always present and always resolvable against the
    # backend's own host (e.g. http://<backend-host>/pdfs/...).
    citations: list[Citation] = []

    # Only populated when type != "draft". A short 1-2 sentence
    # takeaway, distinct from the full `response` text.
    summary: Optional[str] = None

    # Only populated when type != "draft". Verbatim quoted lines from
    # the source GRs, grouped by document.
    supporting_clauses: list[SupportingClause] = []

    # Only populated when type != "draft". False means no relevant GR
    # was found and `response`/`citations` will be empty/near-empty.
    answer_found: Optional[bool] = None

    metadata: dict
    warnings: list[str] = []


# ---------------------------------
# Detect response type
# ---------------------------------
def detect_response_type(query: str):

    query = query.lower()

    if any(word in query for word in [
        "compare",
        "comparison",
        "difference",
        "versus",
        "vs"
    ]):
        return "comparison"

    if any(word in query for word in [
        "conflict",
        "contradiction",
        "inconsistent",
        "issue"
    ]):
        return "conflict"

    if any(word in query for word in [
        "draft",
        "create",
        "prepare",
        "generate"
    ]):
        return "draft"

    return "summary"


# ---------------------------------
# Build a servable PDF URL from metadata
# ---------------------------------
def build_pdf_url(department: str, document: str) -> str:
    """
    Builds a URL pointing at the actual source PDF, served via the
    static mount at /pdfs (backed by data/pdfs/<department>/<document>).

    Department and document names may contain spaces, so both are
    URL-encoded individually.
    """

    department = department or "Unknown"
    document = document or ""

    return f"/pdfs/{quote(department)}/{quote(document)}"


# ---------------------------------
# Attach pdf_url to a list of reference/citation dicts
# ---------------------------------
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


# ---------------------------------
# Create readable response text
# ---------------------------------
def create_response_text(result: dict, response_type: str) -> str:

    if not isinstance(result, dict):
        return str(result)

    if response_type == "draft":
        return result.get(
            "main_content",
            "Response generated successfully."
        )

    return result.get(
        "answer",
        "Response generated successfully."
    )


@router.post("/generate", response_model=GenerateResponse)
def generate(request: GenerateRequest):

    try:

        # ---------------------------------
        # Step 1: Print incoming query
        # ---------------------------------
        print("\n========== STEP 1 ==========")
        print("Query:")
        print(request.query)

        # ---------------------------------
        # Step 2: Retrieve relevant chunks
        # ---------------------------------
        chunks = retrieve(request.query)

        print("\n========== STEP 2 ==========")
        print("Retrieved Chunks:")

        print(
            json.dumps(
                chunks,
                indent=4,
                ensure_ascii=False
            )
        )

        # ---------------------------------
        # Step 3: Detect response type and
        # route to the correct generator
        # ---------------------------------
        response_type = detect_response_type(request.query)

        warnings = []

        if response_type == "draft":

            result = generate_draft(
                query=request.query,
                retrieved_chunks=chunks,
                language=request.language
            )

            citations = result.get("references", []) \
                if isinstance(result, dict) else []

            summary = None
            supporting_clauses = []
            answer_found = None

        else:

            if response_type == "conflict":
                # Phase 6 (dedicated conflict detection) isn't wired
                # in yet - fall back to a normal answer for now so the
                # user still gets a useful response instead of an error.
                warnings.append(
                    "Conflict detection is not yet implemented; "
                    "showing a standard answer instead."
                )

            result = generate_answer(
                query=request.query,
                retrieved_chunks=chunks
            )

            citations = result.get("relevant_grs", []) \
                if isinstance(result, dict) else []

            summary = result.get("summary") if isinstance(result, dict) else None
            supporting_clauses = result.get("supporting_clauses", []) \
                if isinstance(result, dict) else []
            answer_found = result.get("answer_found") if isinstance(result, dict) else None

        print(f"\n========== STEP 3 ({response_type}) ==========")
        print("Generated Result:")
        print(result)

        # ---------------------------------
        # Attach real PDF source links
        # ---------------------------------
        citations = attach_pdf_urls(citations)

        # ---------------------------------
        # Metadata
        # ---------------------------------
        metadata = {
            "documents_retrieved": len(chunks),
            "chunks_used": len(chunks)
        }

        # ---------------------------------
        # Final response
        # ---------------------------------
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

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
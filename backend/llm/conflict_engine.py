import json
import os
import uuid
from typing import Dict, Any, List

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

CONFLICT_PROMPT_TEMPLATE = """
You are an expert legal and administrative assistant for the Government of Maharashtra.
Your task is to analyze a newly generated Government Resolution (GR) document against
a set of retrieved relevant chunks from existing ACTIVE Government Resolutions to detect
any conflicts or inconsistencies.

Categories of Conflicts to check for:
1. Direct Contradiction: The new GR explicitly contradicts a mandate or rule from an active GR.
2. Financial Inconsistency: Conflicting budget allocations, overlapping financial sanctions.
3. Eligibility Inconsistency: Changes in beneficiary criteria that conflict with active GRs without explicitly superseding them.
4. Temporal Conflict: Conflicting dates, deadlines, or timelines.

Existing GR Chunks:
{existing_chunks}

New GR Document Content:
{full_content}

Analyze the documents and return ONLY a strict JSON object matching the following structure.
No markdown code blocks, no additional text, just valid JSON.

{{
    "has_conflicts": true or false,
    "conflict_count": integer,
    "summary": "High-level summary of the conflict analysis",
    "conflicts": [
        {{
            "conflict_id": "unique string id",
            "type": "Direct Contradiction | Financial Inconsistency | Eligibility Inconsistency | Temporal Conflict",
            "severity": "High | Medium | Low",
            "confidence": float between 0.0 and 1.0,
            "existing_gr_id": "string",
            "existing_document": "string",
            "existing_department": "string",
            "existing_chunk_numbers": [integer],
            "existing_clause": "The text from the existing GR",
            "new_clause": "The conflicting text from the new GR",
            "reason": "Detailed explanation of why this is a conflict",
            "recommended_resolution": "Actionable advice to resolve the conflict (e.g. 'Deprecate existing GR' or 'Edit new draft to clarify...')"
        }}
    ],
    "missing_information": ["list of string warnings about missing info"],
    "warnings": ["list of string general warnings"]
}}
"""

def analyze_conflicts(full_content: str, candidate_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Runs the Gemini conflict analysis on the given full document text against retrieved chunks.
    """
    if not candidate_chunks:
        return {
            "has_conflicts": False,
            "conflict_count": 0,
            "summary": "No candidate GRs found for conflict detection. The document is conflict-free by default.",
            "conflicts": [],
            "missing_information": [],
            "warnings": []
        }

    # Format the candidate chunks for the prompt
    formatted_chunks = []
    for i, chunk in enumerate(candidate_chunks, start=1):
        meta = chunk.get("metadata", {})
        chunk_text = chunk.get("text", "")
        doc = meta.get("document", "Unknown Document")
        dept = meta.get("department", "Unknown Department")
        nums = meta.get("chunk_numbers", [meta.get("chunk_number", 0)])
        
        formatted_chunks.append(
            f"--- Chunk from {doc} (Dept: {dept}, Chunk Nums: {nums}) ---\n{chunk_text}\n"
        )
    
    existing_chunks_text = "\n".join(formatted_chunks)

    prompt = CONFLICT_PROMPT_TEMPLATE.format(
        existing_chunks=existing_chunks_text,
        full_content=full_content
    )

    try:
        if not _client:
            raise RuntimeError("Gemini Client not initialized.")
            
        response = None
        max_retries = 5
        backoff = 5
        import time
        
        for attempt in range(max_retries):
            try:
                response = _client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json"
                    )
                )
                break
            except Exception as e:
                if "429" in str(e) and attempt < max_retries - 1:
                    print(f"Rate limit hit during conflict analysis. Retrying in {backoff}s... (attempt {attempt+1}/{max_retries})")
                    time.sleep(backoff)
                    backoff *= 2
                else:
                    raise e
        
        
        # Parse the JSON response
        res_text = response.text.strip()
        if res_text.startswith("```json"):
            res_text = res_text[7:]
        if res_text.endswith("```"):
            res_text = res_text[:-3]
        
        conflict_report = json.loads(res_text.strip())
        
        # Ensure all IDs are populated
        for conflict in conflict_report.get("conflicts", []):
            if not conflict.get("conflict_id"):
                conflict["conflict_id"] = f"conflict_{uuid.uuid4().hex[:8]}"
                
        return conflict_report

    except Exception as e:
        print(f"Error during conflict analysis: {e}")
        return {
            "has_conflicts": False,
            "conflict_count": 0,
            "summary": "Conflict analysis failed due to an internal error.",
            "conflicts": [],
            "missing_information": [],
            "warnings": [f"Error connecting to LLM or parsing response: {str(e)}"]
        }

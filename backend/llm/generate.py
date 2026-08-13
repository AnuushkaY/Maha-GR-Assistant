from __future__ import annotations

import json
import os
import re
import traceback
from collections import defaultdict

from dotenv import load_dotenv
from google import genai

try:
    from llm.prompts import DRAFT_GENERATION_PROMPT, ANSWER_GENERATION_PROMPT
except ImportError:
    ANSWER_GENERATION_PROMPT = """
Role:
You are MAHA-GR-ALIGN, an expert AI assistant for Maharashtra Government Resolutions (GRs).

Purpose:
Answer the user's question using ONLY the retrieved Government Resolution context provided below.

Retrieved Government Resolution Context:
{retrieved_chunks}

User Question:
{query}

Instructions:
1. Answer ONLY using the retrieved context.
2. Return valid JSON.

Return EXACTLY this JSON structure:
{{
    "answer_found": true,
    "answer": "string",
    "relevant_grs": [],
    "supporting_clauses": [],
    "summary": "string"
}}
"""

    DRAFT_GENERATION_PROMPT = """
Role:
You are MAHA-GR-ALIGN, an expert AI assistant for Maharashtra Government Resolutions (GRs).

Purpose:
Answer the user's request using ONLY the retrieved Government Resolution context provided below.

Target Output Language: {language}

Retrieved Government Resolution Context:
{retrieved_chunks}

User Request:
{query}

Instructions:
1. Use ONLY the retrieved context.
2. Return valid JSON.

Return EXACTLY this JSON structure:
{{
    "title": "string",
    "background": "string",
    "objectives": [],
    "main_content": "string",
    "financial_details": "string",
    "references": [],
    "assumptions": []
}}
"""


# ---------------------------------------
# Load Environment Variables
# ---------------------------------------
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "GEMINI_API_KEY not found in .env file"
    )


# ---------------------------------------
# Gemini Client
# ---------------------------------------
client = genai.Client(api_key=api_key)


# ---------------------------------------
# Helper: Aggregate Chunk Number Range
# ---------------------------------------
def _extract_chunk_bounds(chunk_number_value) -> tuple[int, int] | None:
    """
    Parses a chunk_number metadata value into a (start, end) tuple.
    Handles plain ints/int-like strings (e.g. 3 -> (3, 3)) as well as
    merged-range strings produced by retrieve.py (e.g. "1-3" -> (1, 3)).
    Returns None if the value can't be parsed.
    """

    if chunk_number_value is None:
        return None

    text = str(chunk_number_value).strip()

    if not text:
        return None

    if text.isdigit():
        number = int(text)
        return (number, number)

    if "-" in text:
        parts = text.split("-", 1)

        if parts[0].strip().isdigit() and parts[1].strip().isdigit():
            return (int(parts[0].strip()), int(parts[1].strip()))

    return None


def _chunk_range_label(chunks: list[dict]) -> str:
    """
    Given all chunks retrieved for a single document, computes a single
    label describing the full range of chunk numbers covered
    (e.g. "1-3", or just "5" if only one chunk/number is involved).
    Returns "" if no chunk numbers could be parsed.
    """

    starts = []
    ends = []

    for chunk in chunks:

        bounds = _extract_chunk_bounds(
            chunk.get("metadata", {}).get("chunk_number")
        )

        if bounds:
            starts.append(bounds[0])
            ends.append(bounds[1])

    if not starts:
        return ""

    low, high = min(starts), max(ends)

    return str(low) if low == high else f"{low}-{high}"


# ---------------------------------------
# Format Retrieved Context
# (shared by both draft generation and Q&A)
# ---------------------------------------
def format_retrieved_context(retrieved_chunks):
    """
    Groups retrieved chunks by document,
    merges chunk text,
    and prepares the prompt context.

    Returns
    -------
    formatted_chunks : str
    references : list
    """

    grouped_chunks = defaultdict(list)

    # ---------------------------------------
    # Group chunks by document
    # ---------------------------------------
    for chunk in retrieved_chunks:

        metadata = chunk.get(
            "metadata",
            {}
        )

        document = metadata.get(
            "document",
            "Unknown"
        )

        grouped_chunks[document].append(chunk)

    formatted_chunks = ""

    references = []

    seen_documents = set()
    # ---------------------------------------
    # Build one section per Government Resolution
    # ---------------------------------------
    for document, chunks in grouped_chunks.items():

        # Sort chunks by chunk number
        chunks.sort(
            key=lambda chunk: (
                int(
                    chunk["metadata"].get("chunk_number", 0)
                )
                if str(
                    chunk["metadata"].get("chunk_number", "")
                ).isdigit()
                else 0
            )
        )

        first_metadata = chunks[0].get(
            "metadata",
            {}
        )

        # ---------------------------------------
        # Compute the real chunk range covered by
        # ALL chunks retrieved for this document
        # (not just the first one)
        # ---------------------------------------
        chunk_range = _chunk_range_label(chunks)

        # ---------------------------------------
        # Add one reference per document.
        #
        # IMPORTANT: build this as an explicit, minimal dict rather
        # than copying first_metadata wholesale. Raw chunk metadata
        # can contain internal/ingestion-only fields (e.g. a dead
        # local or Google Colab file path from indexing) that must
        # never be exposed in API responses. Only the fields the
        # frontend actually documented/relies on are included here.
        # ---------------------------------------
        if document not in seen_documents:

            reference = {
                "document": document,
                "department": first_metadata.get("department", "Unknown"),
                "language": first_metadata.get("language", "Unknown"),
                "date": first_metadata.get("date", "Unknown"),
                "chunk_number": chunk_range,
            }

            references.append(reference)

            seen_documents.add(document)

        formatted_chunks += f"""
==================================================
Government Resolution

Document      : {document}
Department    : {first_metadata.get("department", "Unknown")}
Language      : {first_metadata.get("language", "Unknown")}
Date          : {first_metadata.get("date", "Unknown")}
Chunk Number  : {chunk_range or "Unknown"}

Content:

"""
        # ---------------------------------------
        # Merge all chunk text
        # ---------------------------------------
        merged_text = ""

        for chunk in chunks:

            text = chunk.get(
                "text",
                ""
            ).strip()

            if text:

                merged_text += text

                merged_text += "\n\n"

        formatted_chunks += merged_text + "\n"

    # ---------------------------------------
    # Debug Output
    # ---------------------------------------
    print("\n========== FORMATTED CONTEXT ==========\n")

    print(formatted_chunks)

    # ---------------------------------------
    # Return
    # ---------------------------------------
    return formatted_chunks, references


# ---------------------------------------
# Shared: Clean + Parse Gemini JSON Output
# ---------------------------------------
def _parse_gemini_json(response_text):
    """
    Strips markdown code fences and extracts the JSON object
    from Gemini's raw text response.
    """

    text = response_text.strip()

    text = text.replace("```json", "")
    text = text.replace("```", "")

    text = text.strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Gemini did not return valid JSON.")

    text = text[start:end + 1]

    print("\n========== CLEANED JSON ==========\n")
    print(text)

    return json.loads(text)


# ---------------------------------------
# Backstop: Enforce Summary Word Limit
# ---------------------------------------
def _enforce_summary_length(summary: str, max_words: int = 35) -> str:
    """
    Safety net for cases where Gemini ignores the summary word-limit
    instruction in the prompt. Prompt instructions are a request, not
    a guarantee - Gemini can still occasionally return a long,
    fact-dense summary.

    Truncates at the last full sentence boundary that fits within
    max_words, rather than cutting mid-sentence. This is a pure
    Python operation - no extra API call - which matters since this
    runs on a free-tier Gemini key with limited request budget.
    """

    if not summary:
        return summary

    words = summary.split()

    if len(words) <= max_words:
        return summary

    sentences = re.split(r'(?<=[.!?])\s+', summary.strip())

    truncated = ""

    for sentence in sentences:

        candidate = (truncated + " " + sentence).strip()

        if len(candidate.split()) <= max_words:
            truncated = candidate
        else:
            break

    if truncated:
        return truncated

    # Fallback: not even the first sentence fits within the limit,
    # so hard-cut at the word boundary as a last resort.
    return " ".join(words[:max_words]) + "..."

def _normalize_supporting_clauses(raw_clauses) -> list[str]:
    """
    Gemini's supporting_clauses shape is not reliable - despite the
    prompt asking for a plain array, Gemini sometimes returns objects
    like {"clause_number": ..., "clause_text": ...} instead of plain
    strings. This coerces whatever shape comes back into a flat list
    of strings so the API response model never breaks.
    """

    if not isinstance(raw_clauses, list):
        return []

    normalized = []

    for item in raw_clauses:

        if isinstance(item, str):
            normalized.append(item)

        elif isinstance(item, dict):
            # Try the most likely text-bearing keys, in order of
            # preference. Fall back to stringifying the whole dict
            # only if nothing recognizable is found, so we never
            # silently drop content.
            text = (
                item.get("clause_text")
                or item.get("clause")
                or item.get("text")
                or None
            )

            if text:
                normalized.append(str(text))
            else:
                normalized.append(str(item))

        else:
            normalized.append(str(item))

    return normalized


# ---------------------------------------
# Generate Answer (Phase 2/3 - Q&A over existing GRs)
# ---------------------------------------
def generate_answer(query, retrieved_chunks):
    """
    Answers a user's question using ONLY the retrieved GR chunks.
    Unlike generate_draft(), this does NOT create a new Government
    Resolution - it answers a question about existing ones, with
    structured citations (relevant GRs + supporting clauses + summary).
    """

    # ---------------------------------------
    # No retrieved documents
    # ---------------------------------------
    if not retrieved_chunks:

        return {
            "answer_found": False,
            "answer":
                "No relevant Government Resolution was found for this "
                "query. Try changing your keywords.",
            "relevant_grs": [],
            "supporting_clauses": [],
            "summary":
                "No matching Government Resolution was found in the "
                "database for this question."
        }

    # ---------------------------------------
    # Format Retrieved Context
    # ---------------------------------------
    formatted_chunks, references = format_retrieved_context(
        retrieved_chunks
    )

    # ---------------------------------------
    # Build Prompt
    # ---------------------------------------
    prompt = ANSWER_GENERATION_PROMPT.format(
        retrieved_chunks=formatted_chunks,
        query=query
    )

    # Uncomment for debugging if needed
    # print("\n========== PROMPT ==========\n")
    # print(prompt)

    try:

        # ---------------------------------------
        # Gemini Generation
        # ---------------------------------------
        response = None
        max_retries = 3
        backoff = 2
        import time
        
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )
                break
            except Exception as e:
                if "429" in str(e) and attempt < max_retries - 1:
                    print(f"Rate limit hit during generation. Retrying in {backoff}s... (attempt {attempt+1}/{max_retries})")
                    time.sleep(backoff)
                    backoff *= 2
                else:
                    raise e

        print("\n========== RAW GEMINI RESPONSE ==========\n")
        print(response.text)

        # ---------------------------------------
        # Parse JSON
        # ---------------------------------------
        answer = _parse_gemini_json(response.text)

        # ---------------------------------------
        # Force Actual References
        # (don't trust Gemini's copy of metadata -
        # use the real, code-computed values so
        # department/document/date/chunk_number are
        # always accurate, exactly as generate_draft
        # already does for its own references)
        # ---------------------------------------
        answer["relevant_grs"] = references

        # ---------------------------------------
        # Enforce Summary Word Limit
        # (backstop in case Gemini ignored the
        # prompt's length instruction)
        # ---------------------------------------
        answer["summary"] = _enforce_summary_length(
            answer.get("summary", ""),
            max_words=35
        )

        answer["supporting_clauses"] = _normalize_supporting_clauses(
            answer.get("supporting_clauses", [])
        )

        return answer

    except json.JSONDecodeError:

        print("\n========== JSON ERROR ==========\n")
        traceback.print_exc()

        return {
            "answer_found": False,
            "answer": "Gemini returned an invalid response.",
            "relevant_grs": references,
            "supporting_clauses": [],
            "summary": "Unable to generate a summary due to an invalid AI response."
        }

    except Exception:

        print("\n========== GEMINI ERROR ==========\n")
        traceback.print_exc()

        return {
            "answer_found": False,
            "answer": "The AI service is temporarily unavailable.",
            "relevant_grs": references,
            "supporting_clauses": [],
            "summary": "Unable to generate a summary because the AI service failed."
        }


# ---------------------------------------
# Generate Draft (Phase 4 - Draft New GR)
# ---------------------------------------
SUPPORTED_DRAFT_LANGUAGES = {"english", "marathi"}


def _normalize_draft_language(language) -> str:
    """
    Normalizes the incoming language parameter to a clean display
    name Gemini can follow ("English" or "Marathi"). Falls back to
    English for anything missing, empty, or unrecognized, rather than
    failing the request outright.
    """

    if not language:
        return "English"

    normalized = str(language).strip().lower()

    if normalized in ("en", "english"):
        return "English"

    if normalized in ("mr", "marathi", "मराठी"):
        return "Marathi"

    return "English"


def generate_draft(query, retrieved_chunks, language="English"):
    """
    Generates a Government Resolution draft using
    retrieved RAG chunks, written in the requested language.

    Parameters
    ----------
    query : str
        The user's drafting request.
    retrieved_chunks : list
        RAG chunks retrieved for this query.
    language : str
        Desired output language for the drafted content
        ("English" or "Marathi"). Defaults to English if
        missing or unrecognized.
    """

    language = _normalize_draft_language(language)

    # ---------------------------------------
    # No retrieved documents
    # ---------------------------------------
    if not retrieved_chunks:

        if language == "Marathi":
            return {
                "title": "संबंधित शासन निर्णय आढळला नाही",
                "background": "",
                "objectives": [],
                "main_content":
                    "या विनंतीसाठी कोणताही संबंधित शासन निर्णय आढळला नाही.",
                "financial_details": "",
                "references": [],
                "assumptions": [
                    "वेक्टर डेटाबेसमध्ये संबंधित शासन निर्णय आढळला नाही."
                ]
            }

        return {
            "title": "No Relevant Government Resolution Found",
            "background": "",
            "objectives": [],
            "main_content":
                "No relevant Government Resolution could be found for this query.",
            "financial_details": "",
            "references": [],
            "assumptions": [
                "The vector database did not return any matching Government Resolution."
            ]
        }

    # ---------------------------------------
    # Format Retrieved Context
    # ---------------------------------------
    formatted_chunks, references = format_retrieved_context(
        retrieved_chunks
    )

    # ---------------------------------------
    # Build Prompt
    # ---------------------------------------
    prompt = DRAFT_GENERATION_PROMPT.format(
        retrieved_chunks=formatted_chunks,
        query=query,
        language=language
    )

    # Uncomment for debugging if needed
    # print("\n========== PROMPT ==========\n")
    # print(prompt)

    try:

        # ---------------------------------------
        # Gemini Generation
        # ---------------------------------------
        response = None
        max_retries = 3
        backoff = 2
        import time
        
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )
                break
            except Exception as e:
                if "429" in str(e) and attempt < max_retries - 1:
                    print(f"Rate limit hit during draft generation. Retrying in {backoff}s... (attempt {attempt+1}/{max_retries})")
                    time.sleep(backoff)
                    backoff *= 2
                else:
                    raise e

        print("\n========== RAW GEMINI RESPONSE ==========\n")
        print(response.text)

        # ---------------------------------------
        # Parse JSON
        # ---------------------------------------
        draft = _parse_gemini_json(response.text)

        # ---------------------------------------
        # Force Actual References
        # ---------------------------------------
        draft["references"] = references

        return draft

    except json.JSONDecodeError:

        print("\n========== JSON ERROR ==========\n")
        traceback.print_exc()

        return {

            "title": "Unable to Generate Response",

            "background": "",

            "objectives": [],

            "main_content":
                "Gemini returned an invalid response.",

            "financial_details": "",

            "references": references,

            "assumptions": [

                "Gemini returned invalid JSON."

            ]

        }

    except Exception:

        print("\n========== GEMINI ERROR ==========\n")
        traceback.print_exc()

        return {

            "title": "Unable to Generate Response",

            "background": "",

            "objectives": [],

            "main_content":
                "The AI service is temporarily unavailable.",

            "financial_details": "",

            "references": references,

            "assumptions": [

                "Gemini API failed."

            ]

        }


# ---------------------------------------
# Local Test
# ---------------------------------------
if __name__ == "__main__":

    fake_chunks = [

        {
            "text":
                "AI Labs may receive grants for research infrastructure.",

            "metadata": {

                "document":
                    "GR_2024.pdf",

                "department":
                    "Higher & Technical Education",

                "language":
                    "en",

                "chunk_number":
                    1,

                "date":
                    "24 June 2026"

            }

        }

    ]

    print("\n\n===== TEST: generate_answer =====\n")

    answer = generate_answer(
        query="Is there funding available for AI laboratories?",
        retrieved_chunks=fake_chunks
    )

    print(json.dumps(answer, indent=4, ensure_ascii=False))

    print("\n\n===== TEST: generate_draft =====\n")

    draft = generate_draft(
        query="Draft AI laboratory funding scheme",
        retrieved_chunks=fake_chunks
    )

    print(json.dumps(draft, indent=4, ensure_ascii=False))
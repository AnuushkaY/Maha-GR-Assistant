"""
Draft Government Resolution Pipeline Orchestrator.
Generates complete Government Resolution documents directly from Gemini
and renders them directly to PDF without field extraction or manual templating.
"""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from typing import Dict, Any, Tuple

from dotenv import load_dotenv
from google import genai

from api.models import DraftGRRequest
from llm.devanagari_utils import (
    get_official_department_name,
    format_date_marathi,
    format_gr_reference_code,
    format_amount_marathi,
    format_indian_number,
    generate_amount_in_words,
    transliterate_officer_name
)
from llm.pdf_generator import generate_gr_pdf
from llm.prompts import COMPLETE_GR_DRAFT_PROMPT

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("DraftPipeline")

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


def _parse_gemini_json_response(text: str) -> Dict[str, Any]:
    """Helper to clean code fences and parse Gemini JSON output."""
    clean = text.strip()
    clean = clean.replace("```json", "").replace("```", "").strip()
    start = clean.find("{")
    end = clean.rfind("}")
    if start != -1 and end != -1:
        clean = clean[start:end + 1]
    return json.loads(clean)


class DraftPipeline:

    @staticmethod
    def process_draft(request: DraftGRRequest) -> Tuple[Dict[str, Any], Dict[str, Any], list]:
        """
        Executes the complete draft generation pipeline:
        1. Validates request
        2. Applies deterministic Python utilities for dates, numbers, currency, and departments
        3. Calls Gemini ONCE to generate the complete Government Resolution document
        """
        start_time = time.time()
        draft_id = f"draft_{uuid.uuid4().hex[:10]}"
        logger.info(f"Draft request received. ID: {draft_id}, GR Ref: {request.gr_ref_number}, Language: {request.draft_language}")

        is_marathi = str(request.draft_language).strip().lower() in ("mr", "marathi", "मराठी")
        target_lang = "Marathi" if is_marathi else "English"

        warnings = []

        # ----------------------------------------------------
        # Step 1: Deterministic Transformations
        # ----------------------------------------------------
        official_dept = get_official_department_name(request.department, language=target_lang)
        formatted_date = format_date_marathi(request.gazette_date) if is_marathi else request.gazette_date
        formatted_gr_code = format_gr_reference_code(request.gr_ref_number)

        amount_num = float(request.total_sanction_amount or 0.0)
        formatted_amount = format_amount_marathi(amount_num) if is_marathi else f"₹{format_indian_number(amount_num)}"
        amount_words = generate_amount_in_words(amount_num, language=target_lang)
        officer_name_trans = transliterate_officer_name(request.officer_name, language=target_lang)

        # Financial Breakdown Summary String
        breakdown_items = request.breakdown_table or []
        breakdown_summary_parts = []
        for item in breakdown_items:
            amt = format_amount_marathi(item.amount) if is_marathi else f"₹{format_indian_number(item.amount)}"
            breakdown_summary_parts.append(f"{item.item_name}: {amt}")
        breakdown_summary_str = ", ".join(breakdown_summary_parts) if breakdown_summary_parts else "None"

        # Terms & Distribution Summary
        terms_str = "\n".join(request.terms_conditions) if isinstance(request.terms_conditions, list) else str(request.terms_conditions)
        dist_str = "\n".join(request.distribution_list) if isinstance(request.distribution_list, list) else str(request.distribution_list)

        # ----------------------------------------------------
        # Step 2: Single Gemini Call to Generate Full Document
        # ----------------------------------------------------
        logger.info("Sending prompt to Gemini to generate full Government Resolution document...")
        gemini_start = time.time()

        prompt = COMPLETE_GR_DRAFT_PROMPT.format(
            language=target_lang,
            department=official_dept,
            gr_ref_number=formatted_gr_code,
            gazette_date=formatted_date,
            subject=request.subject,
            policy_objective=request.policy_objective,
            preamble=request.preamble,
            target_beneficiaries=request.target_beneficiaries,
            eligibility_criteria=request.eligibility_criteria,
            include_financials=request.include_financials,
            total_sanction_amount=amount_num,
            total_amount_formatted=formatted_amount,
            total_amount_in_words=amount_words,
            budget_head=request.budget_head or "N/A",
            breakdown_summary=breakdown_summary_str,
            decision_text=request.decision_text,
            terms_conditions=terms_str,
            officer_name=officer_name_trans,
            officer_designation=request.officer_designation,
            governor_statement=request.governor_statement or "By order and in the name of the Governor of Maharashtra.",
            distribution_list=dist_str
        )

        title = request.subject
        full_content = ""

        try:
            if not _client:
                raise RuntimeError("Gemini Client not initialized.")

            response = None
            max_retries = 3
            backoff = 2
            
            for attempt in range(max_retries):
                try:
                    response = _client.models.generate_content(
                        model="gemini-3.6-flash",
                        contents=prompt
                    )
                    break
                except Exception as e:
                    if "429" in str(e) and attempt < max_retries - 1:
                        logger.warning(f"Rate limit hit during draft generation. Retrying in {backoff}s...")
                        time.sleep(backoff)
                        backoff *= 2
                    else:
                        raise e

            gemini_duration = time.time() - gemini_start
            logger.info(f"Gemini document generation completed in {gemini_duration:.2f}s")

            res_json = _parse_gemini_json_response(response.text)
            title = res_json.get("title", request.subject)
            full_content = res_json.get("full_content", "")

        except Exception as e:
            logger.error(f"Gemini draft generation failed: {e}. Falling back to default document assembly.")
            warnings.append(f"Gemini service error: {str(e)}.")
            full_content = f"GOVERNMENT OF MAHARASHTRA\n{official_dept}\n\nSubject: {request.subject}\n\n{request.decision_text}"

        # (PDF Generation removed as per Phase 6 requirements. JSON is the source of truth.)
        
        structured_draft = {
            "metadata": {
                "draft_id": draft_id,
                "department": official_dept,
                "gr_ref_number": formatted_gr_code,
                "gazette_date": formatted_date,
                "language": target_lang,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")
            },
            "title": title,
            "full_content": full_content
        }

        execution_time = time.time() - start_time
        meta = {
            "execution_time_seconds": round(execution_time, 2),
            "gemini_calls_made": 1,
            "language": target_lang
        }

        return structured_draft, meta, warnings

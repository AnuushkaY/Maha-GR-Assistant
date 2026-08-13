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
    format_date_marathi,
    format_date_english,
    format_amount_marathi,
    generate_amount_in_words,
    format_gr_reference_code,
    get_official_department_name,
    format_indian_number,
    transliterate_officer_name,
    to_devanagari_digits
)
from llm.gr_template_renderer import render_gr_html, parse_markdown_table_to_html
from llm.pdf_generator import generate_gr_pdf, build_gr_html
from llm.prompts import COMPLETE_GR_DRAFT_PROMPT
from llm.translation_pipeline import translate_draft_request

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("DraftPipeline")

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DEBUG_TRACE = os.getenv("DEBUG_TRACE_GR_PIPELINE", "false").lower() == "true"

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


def _map_designation_marathi(desig: str) -> str:
    if not desig:
        return "कार्यासन अधिकारी"
    d_lower = desig.strip().lower()
    if any(k in d_lower for k in ["joint secretary", "सह सचिव"]):
        return "सह सचिव"
    if any(k in d_lower for k in ["deputy secretary", "उप सचिव", "उपसचिव"]):
        return "उप सचिव"
    if any(k in d_lower for k in ["under secretary", "अवर सचिव"]):
        return "अवर सचिव"
    if any(k in d_lower for k in ["desk officer", "कार्यासन अधिकारी"]):
        return "कार्यासन अधिकारी"
    if any(k in d_lower for k in ["section officer", "कक्ष अधिकारी"]):
        return "कक्ष अधिकारी"
    if any(k in d_lower for k in ["director", "संचालक"]):
        return "संचालक"
    if any(k in d_lower for k in ["secretary", "सचिव"]):
        return "सचिव"
    return desig


def _map_designation_english(desig: str) -> str:
    if not desig:
        return "Desk Officer"
    d_lower = desig.strip().lower()
    if any(k in d_lower for k in ["सह सचिव", "joint secretary"]):
        return "Joint Secretary"
    if any(k in d_lower for k in ["उप सचिव", "उपसचिव", "deputy secretary"]):
        return "Deputy Secretary"
    if any(k in d_lower for k in ["अवर सचिव", "under secretary"]):
        return "Under Secretary"
    if any(k in d_lower for k in ["कार्यासन अधिकारी", "desk officer"]):
        return "Desk Officer"
    if any(k in d_lower for k in ["कक्ष अधिकारी", "section officer"]):
        return "Section Officer"
    if any(k in d_lower for k in ["संचालक", "director"]):
        return "Director"
    if any(k in d_lower for k in ["सचिव", "secretary"]):
        return "Secretary"
    return desig


class DraftPipeline:

    @staticmethod
    def process_draft(request: DraftGRRequest) -> Tuple[Dict[str, Any], Dict[str, Any], list]:
        """
        Executes the complete draft generation pipeline:
        1. Translates free-text fields via DRAFT_FIELD_TRANSLATION_PROMPT bidirectionally (English <-> Marathi)
        2. Applies deterministic Python utilities for dates, numbers, currency, and departments
        3. Calls Gemini to generate content
        4. Renders authentic HTML document template directly from structured data
        """
        start_time = time.time()
        draft_id = f"draft_{uuid.uuid4().hex[:10]}"
        is_marathi = str(request.draft_language).strip().lower() in ("mr", "marathi", "मराठी")
        target_lang = "Marathi" if is_marathi else "English"

        warnings = []

        # ----------------------------------------------------
        # Step 0: Field Translation Pipeline (Bidirectional)
        # ----------------------------------------------------
        request = translate_draft_request(request, client=_client, debug=DEBUG_TRACE)

        # ----------------------------------------------------
        # Step 1: Deterministic Transformations
        # ----------------------------------------------------
        official_dept = get_official_department_name(request.department, language=target_lang)
        formatted_date = format_date_marathi(request.gazette_date) if is_marathi else format_date_english(request.gazette_date)
        formatted_gr_code = format_gr_reference_code(request.gr_ref_number)

        amount_num = float(request.total_sanction_amount or 0.0)
        formatted_amount = format_amount_marathi(amount_num) if is_marathi else f"₹{format_indian_number(amount_num)}"
        amount_words = generate_amount_in_words(amount_num, language=target_lang)

        officer_name_formatted = transliterate_officer_name(request.officer_name, language="Marathi") if is_marathi else request.officer_name
        desig_formatted = _map_designation_marathi(request.officer_designation) if is_marathi else _map_designation_english(request.officer_designation)

        # Financial Breakdown Summary String & Table HTML
        breakdown_items = request.breakdown_table or []
        breakdown_summary_parts = []
        table_lines = []
        if breakdown_items:
            if is_marathi:
                table_lines.append("| अ. क्र. | तपशील | रक्कम |")
                table_lines.append("|---|---|---|")
            else:
                table_lines.append("| Sr. No. | Particulars | Amount (Rs.) |")
                table_lines.append("|---|---|---|")

            for idx, item in enumerate(breakdown_items, start=1):
                amt_str = format_amount_marathi(item.amount) if is_marathi else f"₹{format_indian_number(item.amount)}"
                breakdown_summary_parts.append(f"{item.item_name}: {amt_str}")
                idx_str = to_devanagari_digits(idx) if is_marathi else str(idx)
                table_lines.append(f"| {idx_str} | {item.item_name} | {amt_str} |")

        breakdown_summary_str = ", ".join(breakdown_summary_parts) if breakdown_summary_parts else "None"
        table_html = parse_markdown_table_to_html(table_lines, is_marathi=is_marathi) if table_lines else ""

        # Terms & Distribution Summary
        terms_str = "\n".join(request.terms_conditions) if isinstance(request.terms_conditions, list) else str(request.terms_conditions)
        dist_str = "\n".join(request.distribution_list) if isinstance(request.distribution_list, list) else str(request.distribution_list)

        # ----------------------------------------------------
        # Step 2: Single Gemini Call to Generate Full Document Content
        # ----------------------------------------------------
        logger.info(f"Sending prompt to Gemini to generate full Government Resolution document in {target_lang}...")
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
            officer_name=officer_name_formatted,
            officer_designation=desig_formatted,
            governor_statement=request.governor_statement or ("महाराष्ट्राचे राज्यपाल यांच्या आदेशानुसार व नावाने," if is_marathi else "By order and in the name of the Governor of Maharashtra,"),
            distribution_list=dist_str
        )

        title = request.subject
        full_content = ""

        try:
            if not _client:
                raise RuntimeError("Gemini Client not initialized.")

            response = None
            max_retries = 5
            backoff = 5
            
            for attempt in range(max_retries):
                try:
                    response = _client.models.generate_content(
                        model="gemini-3.5-flash-lite",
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
            title = request.subject

        # ----------------------------------------------------
        # Step 3: Structured Template HTML Generation
        # ----------------------------------------------------
        decision_points = []
        if request.decision_text:
            decision_points.append(request.decision_text)
        if request.terms_conditions:
            terms_list = request.terms_conditions if isinstance(request.terms_conditions, list) else [request.terms_conditions]
            decision_points.extend(terms_list)
        
        final_clause_num = to_devanagari_digits(len(decision_points) + 1) if is_marathi else len(decision_points) + 1
        if is_marathi:
            decision_points.append(f"{final_clause_num}. सदर शासन आदेश महाराष्ट्र शासनाच्या www.maharashtra.gov.in या संकेत स्थळावर उपलब्ध करण्यात आला असून, त्याचा सांकेतांक क्र. २०२६०७१५१५४४१२७९०३ असा आहे. हा आदेश डिजिटल स्वाक्षरीने साक्षांकित करुन काढण्यात येत आहे.")
        else:
            decision_points.append(f"{final_clause_num}. This Government Resolution is available on the website of Government of Maharashtra www.maharashtra.gov.in with computer code 202607151544127903. This order is issued under digital signature.")

        dist_items = request.distribution_list if isinstance(request.distribution_list, list) else [request.distribution_list]
        if not dist_items or dist_items == [""]:
            dist_items = [
                "मा.मंत्री यांचे खाजगी सचिव" if is_marathi else "Private Secretary to Hon. Minister",
                "अपर मुख्य सचिव / प्रधान सचिव यांचे स्वीय सहायक, मंत्रालय, मुंबई" if is_marathi else "Personal Assistant to Additional Chief Secretary, Mantralaya, Mumbai",
                "महालेखापाल (लेखा व अनुज्ञेयता), महाराष्ट्र -१/२, मुंबई/नागपूर" if is_marathi else "Accountant General (A&E), Maharashtra I/II, Mumbai/Nagpur",
                "संबंधित विभाग / अधिकारी" if is_marathi else "All concerned officers",
                "निवडनस्ती" if is_marathi else "Select File"
            ]

        structured_data = {
            "department": official_dept,
            "gr_ref_number": formatted_gr_code,
            "gazette_date": formatted_date,
            "subject_summary": request.subject,
            "references": [
                f"(१) सामान्य प्रशासन विभाग, शासन निर्णय क्र. एसआरव्ही-२०१६/प्र.क्र.२९०/कार्या. १२, दिनांक १९/११/२०१६." if is_marathi else "(1) General Administration Department, Government Resolution No. SRV-2016/CR-290/Work-12, dated 19/11/2016.",
                f"(२) {official_dept}, पत्र क्र. {formatted_gr_code}." if is_marathi else f"(2) {official_dept}, Letter No. {formatted_gr_code}."
            ],
            "preamble": request.preamble or request.policy_objective,
            "decision_points": decision_points,
            "breakdown_table_html": table_html,
            "governor_statement": request.governor_statement or ("महाराष्ट्राचे राज्यपाल यांच्या आदेशानुसार व नावाने," if is_marathi else "By order and in the name of the Governor of Maharashtra,"),
            "officer_name": officer_name_formatted,
            "officer_designation": desig_formatted,
            "distribution_list": dist_items
        }

        html_content = render_gr_html(structured_data, is_marathi=is_marathi)

        meta_dict = {
            "draft_id": draft_id,
            "department": official_dept,
            "gr_ref_number": formatted_gr_code,
            "gazette_date": formatted_date,
            "language": target_lang,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")
        }

        structured_draft = {
            "metadata": meta_dict,
            "title": title,
            "full_content": full_content or "\n\n".join([request.subject, official_dept, request.decision_text]),
            "html_content": html_content
        }

        execution_time = time.time() - start_time
        meta = {
            "execution_time_seconds": round(execution_time, 2),
            "gemini_calls_made": 1,
            "language": target_lang
        }

        return structured_draft, meta, warnings

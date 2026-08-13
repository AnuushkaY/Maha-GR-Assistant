"""
Translation Pipeline for Maharashtra Government Resolution (GR) Draft Assistant.
Supports bidirectional translation (English <-> Marathi) for all free-text fields
while preserving numbers, dates, currency figures, GR reference codes, and budget heads.
"""

import json
import logging
import os
import re
from typing import Dict, Any, Optional

from llm.devanagari_utils import transliterate_officer_name
from llm.prompts import DRAFT_FIELD_TRANSLATION_PROMPT

logger = logging.getLogger("TranslationPipeline")


def _is_marathi_language(lang_str: Optional[str]) -> bool:
    if not lang_str:
        return False
    clean = str(lang_str).strip().lower()
    return clean in ("mr", "marathi", "मराठी")


def detect_source_language(request: Any) -> str:
    """
    Detects whether the user's input free-text fields are predominantly Marathi (Devanagari)
    or English.
    Returns 'Marathi' if Devanagari characters outnumber English alphabetic characters,
    otherwise returns 'English'.
    """
    text_samples = []
    
    for attr in ["subject", "policy_objective", "preamble", "target_beneficiaries", "eligibility_criteria", "decision_text"]:
        val = getattr(request, attr, "") or ""
        if isinstance(val, str) and val.strip():
            text_samples.append(val)
            
    for attr in ["terms_conditions", "distribution_list"]:
        val = getattr(request, attr, [])
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    text_samples.append(item)

    combined_text = " ".join(text_samples)
    if not combined_text.strip():
        return "English"

    # Count Devanagari Unicode characters (\u0900 - \u097F)
    devanagari_chars = len(re.findall(r'[\u0900-\u097F]', combined_text))
    # Count English alphabetic characters (a-z, A-Z)
    english_chars = len(re.findall(r'[a-zA-Z]', combined_text))

    if devanagari_chars > english_chars and devanagari_chars > 0:
        return "Marathi"
    return "English"


def translate_draft_request(
    request: Any,
    client: Optional[Any] = None,
    debug: bool = False
) -> Any:
    """
    Executes bidirectional translation on free-text fields of DraftGRRequest:
    - English -> Marathi
    - Marathi -> English
    Skipped if detected source language matches target output language.
    
    Fields translated:
      - subject
      - policy_objective
      - preamble
      - target_beneficiaries
      - eligibility_criteria
      - decision_text
      - terms_conditions
      - distribution_list
      
    Fields UNCHANGED:
      - department (handled via official lookup dictionary)
      - gr_ref_number
      - gazette_date
      - total_sanction_amount
      - budget_head
      - breakdown_table
      - officer_name (transliterated only if target language is Marathi)
      - officer_designation (handled via official translation mapping)
    """
    source_lang = detect_source_language(request)
    target_lang = "Marathi" if _is_marathi_language(getattr(request, "draft_language", "Marathi")) else "English"
    direction = f"{source_lang} -> {target_lang}"

    logger.info(f"Translation Pipeline - Detected Source: {source_lang}, Selected Target: {target_lang}, Direction: {direction}")
    if debug:
        print(f"\n==========================================================")
        print(f" TRANSLATION PIPELINE: {direction}")
        print(f"==========================================================")

    # 1. Prepare raw free-text fields dictionary
    breakdown_items = getattr(request, "breakdown_table", []) or []
    breakdown_item_names = [item.item_name for item in breakdown_items if hasattr(item, "item_name") and getattr(item, "item_name", "")]

    raw_text_fields: Dict[str, Any] = {
        "subject": getattr(request, "subject", "") or "",
        "policy_objective": getattr(request, "policy_objective", "") or "",
        "preamble": getattr(request, "preamble", "") or "",
        "target_beneficiaries": getattr(request, "target_beneficiaries", "") or "",
        "eligibility_criteria": getattr(request, "eligibility_criteria", "") or "",
        "decision_text": getattr(request, "decision_text", "") or "",
        "terms_conditions": getattr(request, "terms_conditions", []) if isinstance(getattr(request, "terms_conditions", []), list) else [getattr(request, "terms_conditions", "")] if getattr(request, "terms_conditions", "") else [],
        "distribution_list": getattr(request, "distribution_list", []) if isinstance(getattr(request, "distribution_list", []), list) else [getattr(request, "distribution_list", "")] if getattr(request, "distribution_list", "") else [],
        "breakdown_item_names": breakdown_item_names
    }

    # 2. Check if translation is required
    if source_lang == target_lang:
        logger.info(f"Source language ({source_lang}) matches target language ({target_lang}). Skipping field translation.")
        if debug:
            print(f"Skipping LLM translation because source and target languages are identical ({source_lang}).")
    else:
        if debug:
            print("\n--- ORIGINAL JSON (BEFORE TRANSLATION) ---")
            print(json.dumps(raw_text_fields, indent=2, ensure_ascii=False))

        translated_fields: Optional[Dict[str, Any]] = None

        if client is not None:
            try:
                prompt = DRAFT_FIELD_TRANSLATION_PROMPT.format(
                    source_language=source_lang,
                    target_language=target_lang,
                    input_json=json.dumps(raw_text_fields, ensure_ascii=False, indent=2)
                )
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )
                resp_text = response.text.strip()
                
                # Clean markdown JSON code fences if present
                if resp_text.startswith("```"):
                    lines = resp_text.splitlines()
                    if lines[0].startswith("```"):
                        lines = lines[1:]
                    if lines and lines[-1].startswith("```"):
                        lines = lines[:-1]
                    resp_text = "\n".join(lines).strip()
                    
                translated_fields = json.loads(resp_text)
                if debug:
                    print("\n--- TRANSLATED JSON (AFTER TRANSLATION) ---")
                    print(json.dumps(translated_fields, indent=2, ensure_ascii=False))
            except Exception as e:
                logger.warning(f"Field translation ({direction}) via Gemini failed: {e}. Preserving original inputs.")
                translated_fields = None

        # Apply translated fields if translation succeeded
        if translated_fields and isinstance(translated_fields, dict):
            if "subject" in translated_fields and translated_fields["subject"]:
                request.subject = str(translated_fields["subject"])
            if "policy_objective" in translated_fields and translated_fields["policy_objective"]:
                request.policy_objective = str(translated_fields["policy_objective"])
            if "preamble" in translated_fields and translated_fields["preamble"]:
                request.preamble = str(translated_fields["preamble"])
            if "target_beneficiaries" in translated_fields and translated_fields["target_beneficiaries"]:
                request.target_beneficiaries = str(translated_fields["target_beneficiaries"])
            if "eligibility_criteria" in translated_fields and translated_fields["eligibility_criteria"]:
                request.eligibility_criteria = str(translated_fields["eligibility_criteria"])
            if "decision_text" in translated_fields and translated_fields["decision_text"]:
                request.decision_text = str(translated_fields["decision_text"])
            if "terms_conditions" in translated_fields and isinstance(translated_fields["terms_conditions"], list):
                request.terms_conditions = translated_fields["terms_conditions"]
            if "distribution_list" in translated_fields and isinstance(translated_fields["distribution_list"], list):
                request.distribution_list = translated_fields["distribution_list"]
            if "breakdown_item_names" in translated_fields and isinstance(translated_fields["breakdown_item_names"], list):
                trans_names = translated_fields["breakdown_item_names"]
                for idx, item in enumerate(breakdown_items):
                    if idx < len(trans_names) and trans_names[idx]:
                        item.item_name = str(trans_names[idx])

    # 3. Target Language Digit & Currency Normalization
    from llm.devanagari_utils import to_western_digits
    if target_lang == "English":
        for attr in ["subject", "policy_objective", "preamble", "target_beneficiaries", "eligibility_criteria", "decision_text"]:
            val = getattr(request, attr, "") or ""
            if isinstance(val, str) and val.strip():
                clean_val = to_western_digits(val).replace("रु.", "Rs.").replace("रु", "Rs.")
                setattr(request, attr, clean_val)
                
        for attr in ["terms_conditions", "distribution_list"]:
            val_list = getattr(request, attr, [])
            if isinstance(val_list, list):
                cleaned_list = [to_western_digits(item).replace("रु.", "Rs.").replace("रु", "Rs.") for item in val_list if isinstance(item, str)]
                setattr(request, attr, cleaned_list)

        if hasattr(request, "breakdown_table") and isinstance(request.breakdown_table, list):
            for item in request.breakdown_table:
                if hasattr(item, "item_name") and item.item_name:
                    item.item_name = to_western_digits(item.item_name).replace("रु.", "Rs.").replace("रु", "Rs.")

    # 3. Officer Name Handling
    # Transliterate officer name ONLY when target language is Marathi
    if getattr(request, "officer_name", None):
        if target_lang == "Marathi":
            trans_name = transliterate_officer_name(request.officer_name, language="Marathi")
            request.officer_name = trans_name
        else:
            # Retain original officer name when target is English
            pass

    return request


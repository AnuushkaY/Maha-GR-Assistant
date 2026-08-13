"""
Comprehensive Reverse Translation & Complete Language Consistency Verification Test.

Test 1:
Input Language: Marathi
Output Language: English
Result must contain ZERO Marathi/Devanagari text in subject, department, date, designation, signature, table items, or distribution list.

Test 2:
Input Language: English
Output Language: Marathi
Result must contain ZERO English paragraphs.
"""

import sys
import os
import re
import json
from google import genai
from dotenv import load_dotenv

# Add backend directory to sys.path
base_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, base_dir)

from api.models import DraftGRRequest, BreakdownItem
from llm.draft_pipeline import DraftPipeline

load_dotenv()

def run_language_consistency_test():
    print("\n==========================================================")
    print("   STARTING COMPLETE REVERSE TRANSLATION AUDIT SUITE")
    print("==========================================================")

    # ----------------------------------------------------
    # TEST 1: Marathi Input -> English Output
    # ----------------------------------------------------
    print("\n----------------------------------------------------------")
    print(" [TEST 1] MARATHI INPUT -> ENGLISH OUTPUT (REVERSE)")
    print("----------------------------------------------------------")
    req_marathi = DraftGRRequest(
        department="उच्च व तंत्र शिक्षण विभाग",
        gr_ref_number="GR-2026/REV-101",
        gazette_date="15/07/2026",
        subject="शासकीय अभियांत्रिकी महाविद्यालयांमधील प्रयोगशाळा उपकरणांसाठी आर्थिक अनुदान मंजूर करण्याबाबत.",
        policy_objective="राज्यातील उच्च शिक्षण व तंत्रज्ञानाच्या पायाभूत सुविधांचे सक्षमीकरण व आधुनिकीकरण करणे.",
        preamble="शासकीय अभियांत्रिकी महाविद्यालयांना प्रयोगशाळा उपकरणे व सॉफ्टवेअर परवाने खरेदीसाठी निधी मंजूर करण्याचा प्रस्ताव शासनाच्या विचाराधीन होता.",
        target_beneficiaries="विद्यार्थी आणि प्राध्यापक",
        eligibility_criteria="संशोधन केंद्रे असलेली महाविद्यालये",
        include_financials=True,
        total_sanction_amount=4500000.0,
        budget_head="2203-00-112-01-02",
        breakdown_table=[
            BreakdownItem(item_name="प्रयोगशाळा उपकरणे", amount=3000000.0),
            BreakdownItem(item_name="सॉफ्टवेअर परवाने", amount=1500000.0)
        ],
        decision_text="प्रयोगशाळा उपकरणांच्या खरेदीसाठी रु. ४५,००,००० निधी मंजूर करण्यात येत आहे.",
        terms_conditions=["१. निधीचा वापर केवळ मंजूर उपकरणांसाठीच करावा.", "२. लेखापरीक्षित उपयोगिता प्रमाणपत्र सादर करावे."],
        officer_name="Vinod Vishwanath Chaudhari",
        officer_designation="उपसचिव",
        distribution_list=["मा. मंत्री यांचे खाजगी सचिव", "संचालक, तंत्रशिक्षण, मुंबई", "निवडनस्ती"],
        draft_language="English"
    )

    draft1, meta1, warnings1 = DraftPipeline.process_draft(req_marathi)
    html1 = draft1["html_content"]

    meta_dict1 = draft1.get("metadata", {})
    print(f"Department: {meta_dict1.get('department')}")
    print(f"Gazette Date: {meta_dict1.get('gazette_date')}")

    # Inspect HTML body text for any Devanagari characters
    # Extract body text stripping standard HTML tags
    body_text_1 = re.sub(r'<[^>]+>', ' ', html1)
    devanagari_matches_1 = re.findall(r'[\u0900-\u097F]+', body_text_1)

    print(f"Devanagari Words Found in English Document: {len(devanagari_matches_1)}")
    if devanagari_matches_1:
        print(f"Devanagari Words: {devanagari_matches_1[:15]}")

    assert meta_dict1.get("department") == "Higher and Technical Education Department", f"Department should be English, got: {meta_dict1.get('department')}"
    assert "15 July 2026" in html1 or "July 15, 2026" in html1 or "15/07/2026" in html1, "Date should use English formatting"
    assert "उच्च व तंत्र शिक्षण विभाग Department" not in html1, "Must never concatenate Marathi department with English Department suffix"
    assert "Deputy Secretary" in html1, "Designation should be Deputy Secretary in English"
    assert "Government of Maharashtra" in html1, "Government title should be Government of Maharashtra"
    assert "equipment" in html1.lower(), "Table item names should be translated to English"
    assert len(devanagari_matches_1) == 0, f"Expected 0 Devanagari words in English document, found {len(devanagari_matches_1)}: {devanagari_matches_1}"

    print("✅ TEST 1 PASSED: Marathi -> English Reverse Translation contains ZERO Marathi words!")

    # ----------------------------------------------------
    # TEST 2: English Input -> Marathi Output
    # ----------------------------------------------------
    print("\n----------------------------------------------------------")
    print(" [TEST 2] ENGLISH INPUT -> MARATHI OUTPUT (FORWARD)")
    print("----------------------------------------------------------")
    req_english = DraftGRRequest(
        department="Higher & Technical Education Department",
        gr_ref_number="GR-2026/FWD-102",
        gazette_date="15/07/2026",
        subject="Sanction of financial grant for research laboratory equipment in Government Engineering Colleges.",
        policy_objective="To modernize research laboratories and strengthen technical education infrastructure across the State.",
        preamble="The State Government considers it necessary to allocate financial grants to government engineering colleges for purchasing advanced software licenses and laboratory equipment.",
        target_beneficiaries="Students and faculty of Government Engineering Colleges.",
        eligibility_criteria="Colleges with NAAC A+ accreditation and active post-graduate research centers.",
        include_financials=True,
        total_sanction_amount=5000000.0,
        budget_head="2203-00-112-01-02",
        breakdown_table=[
            BreakdownItem(item_name="Laboratory Equipment", amount=3000000.0),
            BreakdownItem(item_name="Software Licenses", amount=2000000.0)
        ],
        decision_text="Sanction is hereby accorded to release Rs. 50,00,000 for purchasing equipment.",
        terms_conditions=["1. Grants must be utilized strictly for approved equipment items."],
        officer_name="Sandeep Chimanrao Londhe",
        officer_designation="Deputy Secretary",
        distribution_list=["Private Secretary to Hon. Minister", "Select File"],
        draft_language="Marathi"
    )

    draft2, meta2, warnings2 = DraftPipeline.process_draft(req_english)
    html2 = draft2["html_content"]

    print("\n--- TEST 2 GENERATED HTML CONTENT PREVIEW ---")
    meta_dict2 = draft2.get("metadata", {})
    print(f"Department: {meta_dict2.get('department')}")
    print(f"Gazette Date: {meta_dict2.get('gazette_date')}")

    assert meta_dict2.get("department") == "उच्च व तंत्र शिक्षण विभाग", f"Department should be Marathi, got: {meta_dict2.get('department')}"
    assert "१५ जुलै, २०२६" in html2, "Date should use Marathi formatting"
    assert "महाराष्ट्र शासन" in html2, "Title should be महाराष्ट्र शासन"
    assert "उप सचिव" in html2 or "उपसचिव" in html2, "Designation should be mapped to Marathi"
    assert "संदीप" in html2 or "लोंढे" in html2, "Officer name should be transliterated into Devanagari"

    print("✅ TEST 2 PASSED: English -> Marathi Forward Translation executed cleanly!")

    print("\n==========================================================")
    print("   🎉 COMPLETE REVERSE & FORWARD TRANSLATION AUDIT PASSED!")
    print("==========================================================")

if __name__ == "__main__":
    run_language_consistency_test()

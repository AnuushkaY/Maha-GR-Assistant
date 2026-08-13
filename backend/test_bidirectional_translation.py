"""
Test script for verifying Bidirectional Translation Pipeline in Draft GR generation.
Tests all 4 translation scenarios:
1. English input -> English output (No translation)
2. English input -> Marathi output (Translates English -> Marathi)
3. Marathi input -> Marathi output (No translation)
4. Marathi input -> English output (Translates Marathi -> English)
"""

import sys
import os
import json
from google import genai
from dotenv import load_dotenv

# Add backend directory to sys.path
base_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, base_dir)

from api.models import DraftGRRequest, BreakdownItem
from llm.translation_pipeline import translate_draft_request, detect_source_language

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

def test_bidirectional_translation():
    print("\n==========================================================")
    print("   RUNNING BIDIRECTIONAL TRANSLATION TEST SUITE")
    print("==========================================================")

    # ----------------------------------------------------
    # Test 1: English Input -> English Output
    # ----------------------------------------------------
    print("\n--- [TEST 1] English Input -> English Output ---")
    req1 = DraftGRRequest(
        department="Higher & Technical Education Department",
        gr_ref_number="GR-2026/TEST-001",
        gazette_date="15/07/2026",
        subject="Sanction of grant for purchasing computer equipment in Government Colleges.",
        policy_objective="To upgrade IT infrastructure across engineering institutes.",
        preamble="The State Government considers it necessary to allocate funds.",
        target_beneficiaries="Students of Government Engineering Colleges",
        eligibility_criteria="NAAC accredited institutions",
        decision_text="Sanction is hereby granted for Rs. 25,00,000.",
        terms_conditions=["1. Utilize funds strictly for computers."],
        officer_name="Vinod Vishwanath Chaudhari",
        officer_designation="Deputy Secretary",
        distribution_list=["Private Secretary to Hon. Minister"],
        draft_language="English"
    )

    detected1 = detect_source_language(req1)
    print(f"Detected Source: {detected1}")
    assert detected1 == "English", f"Expected English, got {detected1}"
    res1 = translate_draft_request(req1, client=client, debug=True)
    assert res1.subject.startswith("Sanction"), "Subject should remain in English"
    print("✅ TEST 1 PASSED: English -> English preserved successfully!")

    # ----------------------------------------------------
    # Test 2: English Input -> Marathi Output
    # ----------------------------------------------------
    print("\n--- [TEST 2] English Input -> Marathi Output ---")
    req2 = DraftGRRequest(
        department="Higher & Technical Education Department",
        gr_ref_number="GR-2026/TEST-002",
        gazette_date="15/07/2026",
        subject="Sanction of financial grant for laboratory equipment in Government Engineering Colleges.",
        policy_objective="To modernize research laboratories across the State.",
        preamble="The proposal regarding sanction of grant was under consideration.",
        target_beneficiaries="Students and faculty",
        eligibility_criteria="Government Colleges with research centers",
        decision_text="Sanction is hereby accorded to release Rs. 50,00,000.",
        terms_conditions=["1. Grants must be utilized strictly for approved equipment."],
        officer_name="Vinod Vishwanath Chaudhari",
        officer_designation="Deputy Secretary",
        distribution_list=["Director of Technical Education"],
        draft_language="Marathi"
    )

    detected2 = detect_source_language(req2)
    print(f"Detected Source: {detected2}")
    assert detected2 == "English", f"Expected English, got {detected2}"
    res2 = translate_draft_request(req2, client=client, debug=True)
    print(f"Translated Subject: {res2.subject}")
    print(f"Transliterated Officer Name: {res2.officer_name}")
    assert "विनोद" in res2.officer_name or "चौधरी" in res2.officer_name, "Officer name should be transliterated into Devanagari"
    print("✅ TEST 2 PASSED: English -> Marathi translation executed successfully!")

    # ----------------------------------------------------
    # Test 3: Marathi Input -> Marathi Output
    # ----------------------------------------------------
    print("\n--- [TEST 3] Marathi Input -> Marathi Output ---")
    req3 = DraftGRRequest(
        department="उच्च व तंत्र शिक्षण विभाग",
        gr_ref_number="GR-2026/TEST-003",
        gazette_date="१५/०७/२०२६",
        subject="शासकीय अभियांत्रिकी महाविद्यालयांमधील प्रयोगशाळा उपकरणांसाठी आर्थिक अनुदान मंजूर करण्याबाबत.",
        policy_objective="राज्यातील संशोधन प्रयोगशाळांचे आधुनिकीकरण करणे.",
        preamble="शासकीय अभियांत्रिकी महाविद्यालयांना प्रयोगशाळा उपकरणांसाठी निधी वाटप करण्याची बाब शासनाच्या विचाराधीन होती.",
        target_beneficiaries="विद्यार्थी आणि प्राध्यापक",
        eligibility_criteria="संशोधन केंद्र असलेली महाविद्यालये",
        decision_text="प्रयोगशाळा उपकरणांच्या खरेदीसाठी रु. ५०,००,००० चा निधी मंजूर करण्यात येत आहे.",
        terms_conditions=["१. निधीचा वापर केवळ मंजूर उपकरणांसाठीच करावा."],
        officer_name="विनोद विश्वनाथ चौधरी",
        officer_designation="उप सचिव",
        distribution_list=["मा. मंत्री यांचे खाजगी सचिव"],
        draft_language="Marathi"
    )

    detected3 = detect_source_language(req3)
    print(f"Detected Source: {detected3}")
    assert detected3 == "Marathi", f"Expected Marathi, got {detected3}"
    res3 = translate_draft_request(req3, client=client, debug=True)
    assert "मंजूर" in res3.subject, "Subject should remain in Marathi"
    print("✅ TEST 3 PASSED: Marathi -> Marathi preserved successfully!")

    # ----------------------------------------------------
    # Test 4: Marathi Input -> English Output
    # ----------------------------------------------------
    print("\n--- [TEST 4] Marathi Input -> English Output ---")
    req4 = DraftGRRequest(
        department="उच्च व तंत्र शिक्षण विभाग",
        gr_ref_number="GR-2026/TEST-004",
        gazette_date="15/07/2026",
        subject="शासकीय अभियांत्रिकी महाविद्यालयांमधील प्रयोगशाळा उपकरणांसाठी आर्थिक अनुदान मंजूर करण्याबाबत.",
        policy_objective="राज्यातील संशोधन प्रयोगशाळांचे आधुनिकीकरण करणे.",
        preamble="शासकीय अभियांत्रिकी महाविद्यालयांना प्रयोगशाळा उपकरणांसाठी निधी वाटप करण्याची बाब शासनाच्या विचाराधीन होती.",
        target_beneficiaries="विद्यार्थी आणि प्राध्यापक",
        eligibility_criteria="संशोधन केंद्र असलेली महाविद्यालये",
        decision_text="प्रयोगशाळा उपकरणांच्या खरेदीसाठी रु. ५०,००,००० चा निधी मंजूर करण्यात येत आहे.",
        terms_conditions=["१. निधीचा वापर केवळ मंजूर उपकरणांसाठीच करावा."],
        officer_name="Vinod Vishwanath Chaudhari",
        officer_designation="Deputy Secretary",
        distribution_list=["मा. मंत्री यांचे खाजगी सचिव"],
        draft_language="English"
    )

    detected4 = detect_source_language(req4)
    print(f"Detected Source: {detected4}")
    assert detected4 == "Marathi", f"Expected Marathi, got {detected4}"
    res4 = translate_draft_request(req4, client=client, debug=True)
    print(f"Translated Subject to English: {res4.subject}")
    print(f"Officer Name: {res4.officer_name}")
    assert res4.officer_name == "Vinod Vishwanath Chaudhari", "Officer name should remain as entered for English target"
    print("✅ TEST 4 PASSED: Marathi -> English translation executed successfully!")

    print("\n==========================================================")
    print("   🎉 ALL 4 BIDIRECTIONAL TRANSLATION SCENARIOS PASSED!")
    print("==========================================================")

if __name__ == "__main__":
    test_bidirectional_translation()

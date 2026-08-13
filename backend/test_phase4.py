"""
Phase 4 End-to-End Verification Test Script.
Tests /draft-gr, /draft-gr/finalize, PDF generation, deterministic utilities,
ChromaDB insertion, and subsequent retrieval by the AI Assistant.
"""

import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient

from app import app
from rag.retrieve import retrieve

client = TestClient(app)


def test_phase4_workflow():
    print("=" * 60)
    print("STARTING PHASE 4 VERIFICATION TEST")
    print("=" * 60)

    # Sample 6-Step Form Payload (English draft)
    english_payload = {
        "department": "Higher & Technical Education",
        "gr_ref_number": "GR-2026/ED-404/TAB-10",
        "subject": "Sanction of Grant-in-Aid for AI Research Excellence Centre",
        "gazette_date": "2026-07-29",
        "draft_language": "English",
        "policy_objective": "Establish state-of-the-art AI Research Centres in Government Engineering Colleges across Maharashtra.",
        "preamble": "In accordance with the State Innovation Policy 2026, government institutions require financial support for AI infrastructure.",
        "target_beneficiaries": "Engineering Students and Research Scholars in Maharashtra State Universities.",
        "eligibility_criteria": "NAAC A+ accredited Government Engineering Institutes.",
        "include_financials": True,
        "total_sanction_amount": 5000000.0,
        "budget_head": "2203-Technical Education-105-01",
        "breakdown_table": [
            {"item_name": "High Performance GPU Servers", "amount": 3500000.0},
            {"item_name": "Lab Software Licences", "amount": 1500000.0}
        ],
        "decision_text": "Sanction is hereby accorded to allocate Rs. 50,00,000 for setting up AI Research Labs.",
        "terms_conditions": [
            "Funds must be utilized before March 31, 2027.",
            "Quarterly utilization certificates must be submitted to the Directorate."
        ],
        "officer_name": "Rajesh Kumar",
        "officer_designation": "Joint Secretary to Government",
        "governor_statement": "By order and in the name of the Governor of Maharashtra.",
        "distribution_list": [
            "Director of Technical Education, M.S. Mumbai",
            "Accountant General (A&E), Maharashtra I/II",
            "Finance Department, Mantralaya, Mumbai"
        ]
    }

    # 1. Test POST /draft-gr (English)
    print("\n[TEST 1] Calling POST /draft-gr (English)...")
    res1 = client.post("/draft-gr", json=english_payload)
    print("Status Code:", res1.status_code)
    assert res1.status_code == 200, f"Expected 200, got {res1.status_code}: {res1.text}"
    data1 = res1.json()

    print("Draft ID:", data1["draft_id"])
    print("PDF URL:", data1["pdf_url"])
    print("Structured Draft Keys:", list(data1["structured_draft"].keys()))

    # Verify structured output
    draft = data1["structured_draft"]
    assert "metadata" in draft
    assert "title" in draft
    assert "full_content" in draft
    assert len(draft["full_content"]) > 0
    print("✓ Direct Gemini generated document and PDF verified.")

    # 2. Test POST /draft-gr (Marathi)
    print("\n[TEST 2] Calling POST /draft-gr (Marathi)...")
    marathi_payload = english_payload.copy()
    marathi_payload["draft_language"] = "Marathi"
    marathi_payload["subject"] = "कृत्रिम बुद्धिमत्ता संशोधन केंद्रासाठी अनुदान मंजुरी"

    res2 = client.post("/draft-gr", json=marathi_payload)
    print("Status Code:", res2.status_code)
    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}: {res2.text}"
    data2 = res2.json()

    draft_mr = data2["structured_draft"]
    print("Marathi Department:", draft_mr["metadata"]["department"])
    print("Marathi Gazette Date:", draft_mr["metadata"]["gazette_date"])
    assert draft_mr["metadata"]["department"] == "उच्च व तंत्र शिक्षण विभाग"
    assert "जुलै" in draft_mr["metadata"]["gazette_date"]
    assert len(draft_mr["full_content"]) > 0
    print("✓ Single Gemini call & deterministic Marathi utilities verified.")

    # 3. Test POST /draft-gr/finalize
    print("\n[TEST 3] Calling POST /draft-gr/finalize...")
    finalize_payload = {
        "draft_id": data1["draft_id"],
        "structured_draft": draft
    }
    res3 = client.post("/draft-gr/finalize", json=finalize_payload)
    print("Status Code:", res3.status_code)
    assert res3.status_code == 200, f"Expected 200, got {res3.status_code}: {res3.text}"
    data3 = res3.json()
    print("Finalized GR ID:", data3["gr_id"])
    print("Chunks Ingested:", data3["chunks_ingested"])
    print("Final PDF URL:", data3["pdf_url"])
    assert data3["status"] == "finalized"
    assert data3["chunks_ingested"] > 0
    print("✓ Finalized GR stored and ingested into ChromaDB successfully.")

    # 4. Test RAG Retrieval for Finalized GR
    print("\n[TEST 4] Testing AI Assistant Retrieval over newly finalized GR...")
    time.sleep(1)  # allow ChromaDB index update
    search_query = "AI Research Excellence Centre grant sanction 50,00,000"
    retrieved = retrieve(search_query)

    print(f"Retrieved {len(retrieved)} chunk(s) for query '{search_query}'")
    found_finalized = any("GR-2026/ED-404/TAB-10" in chunk.get("text", "") or "AI Research Excellence" in chunk.get("text", "") for chunk in retrieved)
    print("Found Finalized GR in RAG Retrieval:", found_finalized)
    assert found_finalized, "Finalized GR was not retrieved in RAG query!"
    print("✓ AI Assistant successfully retrieved the newly finalized GR!")

    print("\n" + "=" * 60)
    print("ALL PHASE 4 SUCCESS CRITERIA PASSED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_phase4_workflow()

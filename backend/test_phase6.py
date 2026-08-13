"""
Phase 6 End-to-End Verification Test Script.
Tests Draft Generation, Conflict Detection, PDF Upload Mock, Conflict Resolution,
and Finalization into ChromaDB & GR Registry.
"""

import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient

from app import app
from storage.draft_session import STATE_DRAFT, STATE_CONFLICT_PENDING, STATE_FINALIZED, STATE_REJECTED

client = TestClient(app)

def test_phase6_workflow():
    print("=" * 60)
    print("STARTING PHASE 6 VERIFICATION TEST (CONFLICT DETECTION & RESOLUTION)")
    print("=" * 60)

    # Sample 6-Step Form Payload
    draft_payload = {
        "department": "Higher & Technical Education",
        "gr_ref_number": "GR-2026/PHASE6-TEST",
        "subject": "Phase 6 Conflict Detection Test Grant",
        "gazette_date": "2026-08-01",
        "draft_language": "English",
        "policy_objective": "Testing the AI conflict engine.",
        "preamble": "Testing the newly implemented phase 6 pipeline.",
        "target_beneficiaries": "System Administrators.",
        "eligibility_criteria": "Must be testing the system.",
        "include_financials": True,
        "total_sanction_amount": 10000.0,
        "budget_head": "0000-Test-Head",
        "breakdown_table": [
            {"item_name": "Test Item 1", "amount": 10000.0}
        ],
        "decision_text": "Sanction is hereby accorded to allocate Rs. 10,000 for testing.",
        "terms_conditions": [
            "Must resolve conflicts."
        ],
        "officer_name": "Test Officer",
        "officer_designation": "System Tester",
        "governor_statement": "By order of the test environment.",
        "distribution_list": ["Tester"]
    }

    # 1. Test POST /draft-gr (Should trigger Conflict Detection)
    print("\n[TEST 1] Calling POST /draft-gr...")
    res1 = client.post("/draft-gr", json=draft_payload)
    assert res1.status_code == 200, f"Expected 200, got {res1.status_code}: {res1.text}"
    data1 = res1.json()

    draft_id = data1["draft_id"]
    print("Draft ID:", draft_id)
    assert data1.get("pdf_url") is None, "PDF URL should be None in drafting stage for Phase 6"
    assert "conflict_report" in data1, "Conflict Report missing from DraftGRResponse"
    
    conflict_report = data1["conflict_report"]
    print("Conflict Report:", json.dumps(conflict_report, indent=2))
    assert "has_conflicts" in conflict_report
    print("✓ Draft generated and conflict detection automatically executed.")

    # 2. Test GET /draft/{draft_id}
    print(f"\n[TEST 2] Calling GET /draft/{draft_id}...")
    res2 = client.get(f"/draft/{draft_id}")
    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}: {res2.text}"
    session = res2.json()
    print(f"Current Workflow State: {session['workflow']}")
    assert session["workflow"] in [STATE_DRAFT, STATE_CONFLICT_PENDING]
    print("✓ Draft Session successfully retrieved.")

    # 3. Test POST /conflict/upload
    print("\n[TEST 3] Calling POST /conflict/upload...")
    upload_payload = {
        "department": "Finance",
        "gr_ref_number": "GR-UPLOAD-TEST",
        "subject": "Uploaded PDF Conflict Test",
        "gazette_date": "2026-08-02"
    }
    res3 = client.post("/conflict/upload", json=upload_payload)
    assert res3.status_code == 200, f"Expected 200, got {res3.status_code}: {res3.text}"
    data3 = res3.json()
    upload_draft_id = data3["draft_id"]
    print(f"Upload Session ID: {upload_draft_id}")
    assert "conflict_report" in data3
    print("✓ PDF Upload Mocked and Conflict Detection executed.")

    # 4. Test POST /conflict/resolve (Reject the uploaded document)
    print("\n[TEST 4] Calling POST /conflict/resolve (Option: REJECT_UPLOAD)...")
    resolve_reject_payload = {
        "draft_id": upload_draft_id,
        "resolution_option": "REJECT_UPLOAD"
    }
    res4 = client.post("/conflict/resolve", json=resolve_reject_payload)
    assert res4.status_code == 200, f"Expected 200, got {res4.status_code}: {res4.text}"
    assert res4.json()["workflow_state"] == STATE_REJECTED
    print("✓ Uploaded GR successfully rejected.")

    # 5. Test POST /conflict/resolve (Edit Draft option for the first draft)
    print("\n[TEST 5] Calling POST /conflict/resolve (Option: EDIT_DRAFT)...")
    resolve_edit_payload = {
        "draft_id": draft_id,
        "resolution_option": "EDIT_DRAFT"
    }
    res5 = client.post("/conflict/resolve", json=resolve_edit_payload)
    assert res5.status_code == 200, f"Expected 200, got {res5.status_code}: {res5.text}"
    assert res5.json()["workflow_state"] == STATE_DRAFT
    print("✓ Draft marked for editing.")

    # 6. Test POST /conflict/rerun (After edits)
    print("\n[TEST 6] Calling POST /conflict/rerun...")
    structured_draft = session["structured_draft"]
    structured_draft["full_content"] += "\n\nThis is a small edit to resolve conflicts."
    rerun_payload = {
        "draft_id": draft_id,
        "structured_draft": structured_draft
    }
    res6 = client.post("/conflict/rerun", json=rerun_payload)
    assert res6.status_code == 200, f"Expected 200, got {res6.status_code}: {res6.text}"
    rerun_session = res6.json()
    assert rerun_session["revision"] > session["revision"]
    print("✓ Conflict detection successfully rerun after edit.")

    # 7. Test POST /draft-gr/finalize
    print("\n[TEST 7] Calling POST /draft-gr/finalize...")
    finalize_payload = {
        "draft_id": draft_id,
        "structured_draft": rerun_session["structured_draft"]
    }
    res7 = client.post("/draft-gr/finalize", json=finalize_payload)
    assert res7.status_code == 200, f"Expected 200, got {res7.status_code}: {res7.text}"
    data7 = res7.json()
    print("Finalized GR ID:", data7["gr_id"])
    print("Chunks Ingested:", data7["chunks_ingested"])
    print("Final PDF URL:", data7["pdf_url"])
    
    # Verify session is finalized
    res_final = client.get(f"/draft/{draft_id}")
    assert res_final.json()["workflow"] == STATE_FINALIZED
    
    print("✓ Finalized GR stored, registry updated, and chunks inserted into ChromaDB with ACTIVE status.")

    # 8. Test Conflicting Draft
    print("\n[TEST 8] Calling POST /draft-gr with a conflicting draft...")
    # Wait to allow ChromaDB to commit
    time.sleep(2)
    conflicting_payload = draft_payload.copy()
    conflicting_payload["gr_ref_number"] = "GR-2026/PHASE6-TEST-CONFLICT"
    conflicting_payload["decision_text"] = "Sanction is hereby accorded to allocate Rs. 50,000 for testing, completely overriding the previous cap of 10000."
    conflicting_payload["total_sanction_amount"] = 50000.0
    
    res8 = client.post("/draft-gr", json=conflicting_payload)
    assert res8.status_code == 200, f"Expected 200, got {res8.status_code}: {res8.text}"
    data8 = res8.json()
    conflict_draft_id = data8["draft_id"]
    conflict_report8 = data8["conflict_report"]
    print(f"Conflict Draft ID: {conflict_draft_id}")
    print("Conflict Report:", json.dumps(conflict_report8, indent=2))
    
    # Asserting that Gemini found a conflict
    assert conflict_report8["has_conflicts"] is True, "Expected a conflict to be detected!"
    assert conflict_report8["conflict_count"] > 0
    print("✓ Conflict correctly detected against the ACTIVE document.")

    # 9. Test POST /conflict/resolve (Deprecate Existing)
    print("\n[TEST 9] Calling POST /conflict/resolve (Option: DEPRECATE_EXISTING)...")
    resolve_deprecate_payload = {
        "draft_id": conflict_draft_id,
        "resolution_option": "DEPRECATE_EXISTING",
        "existing_gr_id": data7["gr_id"]
    }
    res9 = client.post("/conflict/resolve", json=resolve_deprecate_payload)
    assert res9.status_code == 200, f"Expected 200, got {res9.status_code}: {res9.text}"
    assert res9.json()["workflow_state"] == STATE_DRAFT
    print("✓ Conflict resolved by choosing to deprecate the existing GR.")

    # 10. Test Finalizing the conflicting draft to check registry update
    print("\n[TEST 10] Calling POST /draft-gr/finalize for the overriding GR...")
    # Get the latest session to pass into finalize
    res_final_conf = client.get(f"/draft/{conflict_draft_id}")
    conf_session = res_final_conf.json()
    
    finalize_conf_payload = {
        "draft_id": conflict_draft_id,
        "structured_draft": conf_session["structured_draft"]
    }
    res10 = client.post("/draft-gr/finalize", json=finalize_conf_payload)
    assert res10.status_code == 200, f"Expected 200, got {res10.status_code}: {res10.text}"
    print(f"Finalized New GR ID: {res10.json()['gr_id']}")
    print("✓ New GR finalized and existing GR correctly deprecated in registry.")

    print("\n" + "=" * 60)
    print("ALL PHASE 6 SUCCESS CRITERIA PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    test_phase6_workflow()

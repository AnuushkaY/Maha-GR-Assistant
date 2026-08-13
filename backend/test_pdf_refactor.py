import os
import sys
import json

sys.stdout.reconfigure(encoding='utf-8')

from api.models import DraftGRRequest
from llm.draft_pipeline import DraftPipeline
from llm.pdf_generator import generate_gr_pdf

def test_language_generation(lang: str, out_pdf: str):
    print(f"\n==========================================")
    print(f"Testing Generation for Draft Language: {lang}")
    print(f"==========================================")

    req = DraftGRRequest(
        department="Higher & Technical Education",
        gr_ref_number="GR-2026/TEST-LANG-" + lang.upper(),
        subject=f"Financial grant for research laboratories in engineering colleges ({lang})",
        gazette_date="2026-08-01",
        draft_language=lang,
        policy_objective="To promote research infrastructure in state engineering colleges.",
        preamble="The State Government considers it necessary to allocate funds for modernizing research equipment.",
        target_beneficiaries="Government Engineering Colleges",
        eligibility_criteria="State accredited institutes",
        include_financials=True,
        total_sanction_amount=4500000.0,
        budget_head="2203-0101",
        breakdown_table=[
            {"item_name": "Equipment Upgrade", "amount": 2500000.0},
            {"item_name": "Lab Software Licenses", "amount": 2000000.0}
        ],
        decision_text="Sanction is hereby accorded to allocate Rs. 45,00,000 for research laboratories.",
        terms_conditions=[
            "Funds must be utilized within the current financial year.",
            "Utilization certificates must be submitted to the directorate."
        ],
        officer_name="Dilip Jagtap",
        officer_designation="Deputy Secretary",
        distribution_list=[
            "Secretary to Hon. Governor",
            "Director of Technical Education"
        ]
    )

    structured_draft, meta, warnings = DraftPipeline.process_draft(req)
    print("Language in Meta:", meta.get("language"))
    print("Department in Meta:", meta.get("department"))
    print("\n--- SAMPLE CONTENT HEADER ---")
    print(structured_draft.get("full_content")[:600])

    is_marathi = str(meta.get("language")).strip().lower() in ("mr", "marathi", "मराठी")
    generate_gr_pdf(structured_draft.get("full_content"), out_pdf, is_marathi=is_marathi, metadata=meta)
    print(f"Generated PDF ({lang}): {out_pdf}, Size: {os.path.getsize(out_pdf)} bytes")

if __name__ == "__main__":
    test_language_generation("English", "test_gr_english.pdf")
    test_language_generation("Marathi", "test_gr_marathi.pdf")

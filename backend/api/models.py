"""
Pydantic Request and Response Models for Phase 4 (Draft Government Resolution).
"""

from typing import List, Optional, Union, Dict, Any
from pydantic import BaseModel, Field


# ----------------------------------------------------
# Form Step 4 Item Model
# ----------------------------------------------------
class BreakdownItem(BaseModel):
    item_name: str = Field(..., description="Name of particular/expense item")
    amount: float = Field(..., description="Amount sanctioned for this item in INR")


# ----------------------------------------------------
# 6-Step Draft GR Request Model
# ----------------------------------------------------
class DraftGRRequest(BaseModel):
    # Step 1: Resolution Metadata
    department: str = Field(..., description="Administrative Department name (e.g. Higher & Technical Education)")
    gr_ref_number: str = Field(..., description="Official GR Reference Number")
    subject: str = Field(..., description="Subject of the Government Resolution")
    gazette_date: str = Field(..., description="Gazette Date (YYYY-MM-DD or DD/MM/YYYY)")
    draft_language: Optional[str] = Field("English", description="Target draft language: 'English' or 'Marathi'")

    # Step 2: Purpose & Preamble
    policy_objective: str = Field(..., description="Core Policy Objective")
    preamble: str = Field(..., description="Background / Preamble text")

    # Step 3: Beneficiaries
    target_beneficiaries: str = Field(..., description="Target Beneficiaries")
    eligibility_criteria: str = Field(..., description="Eligibility Criteria")

    # Step 4: Financial Sanctions
    include_financials: bool = Field(True, description="Whether financial allocation is included")
    total_sanction_amount: Optional[Union[float, int, str]] = Field(0.0, description="Total sanctioned amount in INR")
    budget_head: Optional[str] = Field("", description="Budget Head code/description")
    breakdown_table: Optional[List[BreakdownItem]] = Field([], description="Financial breakdown items table")

    # Step 5: Government Order
    decision_text: str = Field(..., description="Government Decision text")
    terms_conditions: Union[List[str], str] = Field(..., description="Terms and Conditions")

    # Step 6: Signatory
    officer_name: str = Field(..., description="Signing Officer Name")
    officer_designation: str = Field(..., description="Signing Officer Designation")
    governor_statement: Optional[str] = Field(
        "By order and in the name of the Governor of Maharashtra.",
        description="Official Governor statement"
    )
    distribution_list: Union[List[str], str] = Field([], description="Copy distribution list")


# ----------------------------------------------------
# Finalize Request Model
# ----------------------------------------------------
class FinalizeGRRequest(BaseModel):
    draft_id: Optional[str] = Field(None, description="Unique ID of the draft to finalize")
    structured_draft: Dict[str, Any] = Field(..., description="Full structured JSON of the finalized GR")


# ----------------------------------------------------
# Draft GR Response Model
# ----------------------------------------------------
class DraftGRResponse(BaseModel):
    draft_id: str
    structured_draft: Dict[str, Any]
    pdf_url: str
    metadata: Dict[str, Any]
    warnings: List[str] = []


# ----------------------------------------------------
# Finalize Response Model
# ----------------------------------------------------
class FinalizeGRResponse(BaseModel):
    gr_id: str
    status: str
    message: str
    chunks_ingested: int
    pdf_url: str

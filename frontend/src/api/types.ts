export interface BreakdownItem {
  item_name: string;
  amount: number;
}

export interface DraftGRRequest {
  department: string;
  gr_ref_number: string;
  subject: string;
  gazette_date: string;
  draft_language?: string;
  policy_objective: string;
  preamble: string;
  target_beneficiaries: string;
  eligibility_criteria: string;
  include_financials: boolean;
  total_sanction_amount?: number | string;
  budget_head?: string;
  breakdown_table?: BreakdownItem[];
  decision_text: string;
  terms_conditions: string[] | string;
  officer_name: string;
  officer_designation: string;
  governor_statement?: string;
  distribution_list?: string[] | string;
}

export interface ConflictItem {
  conflict_id: string;
  type: string;
  severity: string;
  confidence: number;
  existing_gr_id: string;
  existing_document: string;
  existing_department: string;
  existing_chunk_numbers: number[];
  existing_clause: string;
  new_clause: string;
  reason: string;
  recommended_resolution: string;
}

export interface ConflictReport {
  has_conflicts: boolean;
  conflict_count: number;
  summary: string;
  conflicts: ConflictItem[];
  missing_information: string[];
  warnings: string[];
}

export interface DraftGRResponse {
  draft_id: string;
  structured_draft: Record<string, any>;
  pdf_url?: string | null;
  metadata: Record<string, any>;
  conflict_report?: ConflictReport | null;
  warnings: string[];
}

export interface FinalizeGRRequest {
  draft_id?: string | null;
  structured_draft: Record<string, any>;
}

export interface FinalizeGRResponse {
  gr_id: string;
  status: string;
  message: string;
  chunks_ingested: number;
  pdf_url: string;
}

export interface ResolveConflictRequest {
  draft_id: string;
  resolution_option: string; // "DEPRECATE_EXISTING", "EDIT_DRAFT", "REJECT_UPLOAD"
  conflict_id?: string;
  existing_gr_id?: string;
}

export interface ResolveConflictResponse {
  draft_id: string;
  workflow_state: string;
  message: string;
}

export interface UploadGRRequest {
  department: string;
  gr_ref_number: string;
  subject: string;
  gazette_date: string;
}

export interface UploadGRResponse {
  draft_id: string;
  structured_draft: Record<string, any>;
  conflict_report: ConflictReport;
  workflow_state: string;
}

export interface GenerateRequest {
  query: string;
  language?: string;
}

export interface Citation {
  department: string;
  document: string;
  date: string;
  chunk_number: string;
  pdf_url: string;
}

// export interface SupportingClause {
//   document: string;
//   clauses: string[];
// }

export interface GenerateResponse {
  type: string;
  response: string;
  draft: Record<string, any>;
  citations: Citation[];
  summary?: string | null;
  supporting_clauses: string[];
  answer_found?: boolean | null;
  metadata: Record<string, any>;
  warnings: string[];
}

export interface DraftSession {
  draft_id: string;
  structured_draft: Record<string, any>;
  workflow: string;
  conflict_report?: ConflictReport;
  resolution?: string;
  revision?: number;
  created_at?: string;
  updated_at?: string;
}

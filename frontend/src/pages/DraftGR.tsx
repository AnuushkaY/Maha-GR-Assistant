import React, { useState } from 'react';
import {
  FileEdit,
  Sparkles,
  FileText,
  Plus,
  Trash2,
  Download,
  Layers,
} from 'lucide-react';
import type { DraftGRRequest, BreakdownItem, DraftGRResponse, ConflictReport } from '../api/types';
import { apiService } from '../api/services';
import { ConflictAnalysisPanel } from '../components/conflict/ConflictAnalysisPanel';
import { PDFViewerModal } from '../components/common/PDFViewerModal';
import { useLanguage } from '../context/LanguageContext';

export const DraftGR: React.FC = () => {
  const { isMarathi } = useLanguage();

  // Form State strictly following the 19 backend fields
  const [formData, setFormData] = useState<DraftGRRequest>({
    department: 'Higher and Technical Education Department',
    gr_ref_number: 'GR-2026/HTE-101',
    subject: 'शासकीय अभियांत्रिकी महाविद्यालयांमधील संशोधन प्रयोगशाळांसाठी आर्थिक सहाय्य मंजूर करण्याबाबत.',
    gazette_date: '३० जुलै, २०२६',
    draft_language: isMarathi ? 'Marathi' : 'English',
    policy_objective: 'राज्यभरातील उच्च शिक्षण क्षेत्रातील पायाभूत सुविधा अधिक मजबूत करणे आणि विद्यार्थ्यांना तसेच संशोधकांना अत्याधुनिक संशोधन सुविधा उपलब्ध करून देणे.',
    preamble: 'राज्यातील मान्यताप्राप्त शासकीय अभियांत्रिकी महाविद्यालयांमधील संशोधन प्रयोगशाळा आधुनिक उपकरणांनी व अद्ययावत सॉफ्टवेअर परवान्यांनी सुसज्ज करणे अत्यंत आवश्यक आहे.',
    target_beneficiaries: 'मान्यताप्राप्त शासकीय अभियांत्रिकी महाविद्यालये, प्राध्यापक व संशोधक विद्यार्थी.',
    eligibility_criteria: 'महाराष्ट्र शासनाच्या उच्च व तंत्र शिक्षण विभागांतर्गत येणारी मान्यताप्राप्त शासकीय अभियांत्रिकी महाविद्यालये.',
    include_financials: true,
    total_sanction_amount: 4500000,
    budget_head: '२२०३-तांत्रिक शिक्षण (२०२)(००)(०१) प्रयोगशाळा सक्षमीकरण',
    breakdown_table: [
      { item_name: 'प्रयोगशाळा उपकरणे (Laboratory Equipment)', amount: 3000000 },
      { item_name: 'सॉफ्टवेअर परवाने (Software Licenses)', amount: 1500000 },
    ],
    decision_text: 'उच्च व तंत्र शिक्षण विभागांतर्गत मान्यताप्राप्त शासकीय अभियांत्रिकी महाविद्यालयांमधील संशोधन प्रयोगशाळांच्या विकासासाठी एकूण रु. ४५,००,०००/- इतके आर्थिक सहाय्य मंजूर करण्यात येत आहे.',
    terms_conditions: [
      'निधीचा वापर केवळ संशोधन प्रयोगशाळांच्या उपकरणांची खरेदी व आवश्यक सॉफ्टवेअर परवान्यांसाठीच करण्यात यावा.',
      'सर्व खरेदी प्रक्रिया ई-निविदा (e-Tendering) पद्धतीचा वापर करून पार पाडणे अनिवार्य राहील.',
      'खर्चाचे नियमानुसार सक्षम प्राधिकरणाकडून लेखापरीक्षण (Audit) करून उपयोगिता प्रमाणपत्र सादर करावे.',
    ],
    officer_name: 'दिलीप व. जगताप',
    officer_designation: 'उपसचिव, महाराष्ट्र शासन',
    governor_statement: 'By order and in the name of the Governor of Maharashtra.',
    distribution_list: [
      'प्रधान सचिव, उच्च व तंत्र शिक्षण विभाग, मंत्रालय, मुंबई.',
      'वित्त विभाग, मंत्रालय, मुंबई.',
      'संचालक, तंत्र शिक्षण संचालनालय, महाराष्ट्र राज्य, मुंबई.',
    ],
  });

  const [loading, setLoading] = useState(false);
  const [draftResponse, setDraftResponse] = useState<DraftGRResponse | null>(null);
  const [conflictReport, setConflictReport] = useState<ConflictReport | null>(null);
  const [resolving, setResolving] = useState(false);
  const [finalizedPdfUrl, setFinalizedPdfUrl] = useState<string | null>(null);
  const [isPdfModalOpen, setIsPdfModalOpen] = useState(false);

  // Financial breakdown helpers
  const handleAddBreakdownItem = () => {
    setFormData((prev) => ({
      ...prev,
      breakdown_table: [...(prev.breakdown_table || []), { item_name: '', amount: 0 }],
    }));
  };

  const handleRemoveBreakdownItem = (index: number) => {
    setFormData((prev) => ({
      ...prev,
      breakdown_table: (prev.breakdown_table || []).filter((_, i) => i !== index),
    }));
  };

  const handleBreakdownChange = (index: number, field: keyof BreakdownItem, value: any) => {
    const updated = [...(formData.breakdown_table || [])];
    updated[index] = { ...updated[index], [field]: value };
    setFormData((prev) => ({ ...prev, breakdown_table: updated }));
  };

  // Submit Drafting Form -> Call backend POST /draft-gr
  const handleGenerateDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setConflictReport(null);
    setFinalizedPdfUrl(null);

    try {
      const response = await apiService.createDraftGR(formData);
      setDraftResponse(response);
      if (response.conflict_report) {
        setConflictReport(response.conflict_report);
      }
    } catch (error) {
      console.error('Error generating draft GR:', error);
      alert('Failed to generate draft GR. Please check backend connection.');
    } finally {
      setLoading(false);
    }
  };

  // Handle Conflict Resolution
  const handleResolveConflict = async (
    option: 'DEPRECATE_EXISTING' | 'EDIT_DRAFT' | 'REJECT_UPLOAD',
    existingGrId?: string
  ) => {
    if (!draftResponse?.draft_id) return;
    setResolving(true);

    try {
      await apiService.resolveConflict({
        draft_id: draftResponse.draft_id,
        resolution_option: option,
        existing_gr_id: existingGrId,
      });

      if (option === 'DEPRECATE_EXISTING') {
        // Clear conflicts and allow finalization
        setConflictReport({
          has_conflicts: false,
          conflict_count: 0,
          summary: 'Conflicts resolved: Existing conflicting GR deprecated. Proceed to finalize.',
          conflicts: [],
          missing_information: [],
          warnings: [],
        });
      } else if (option === 'EDIT_DRAFT') {
        alert('Workflow reset to DRAFT mode. Modify form inputs and click Generate to re-verify.');
      }
    } catch (error) {
      console.error('Error resolving conflict:', error);
      alert('Failed to resolve conflict.');
    } finally {
      setResolving(false);
    }
  };

  // Finalize GR -> Call backend POST /draft-gr/finalize
  const handleFinalizeGR = async () => {
    if (!draftResponse?.structured_draft) return;
    setLoading(true);

    try {
      const response = await apiService.finalizeDraftGR({
        draft_id: draftResponse.draft_id,
        structured_draft: draftResponse.structured_draft,
      });

      setFinalizedPdfUrl(response.pdf_url);
      setIsPdfModalOpen(true);
    } catch (error) {
      console.error('Error finalizing GR:', error);
      alert('Failed to finalize GR.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center space-x-3">
          <FileEdit className="w-8 h-8 text-orange-600" />
          <span>{isMarathi ? 'शासन निर्णय मसुदा जनरेटर' : 'Official Gazette GR Drafting System'}</span>
        </h1>
        <p className="text-slate-500 text-xs md:text-sm mt-1">
          Strictly consumes backend 19-field draft schema, generates formatted Gazette text, and performs automated policy conflict scans.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left: Input Form (19 Fields Only) */}
        <div className="lg:col-span-7 space-y-6">
          <form onSubmit={handleGenerateDraft} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider flex items-center space-x-2">
                <Layers className="w-4 h-4 text-blue-700" />
                <span>6-Step Gazette Form Specification</span>
              </span>
              <span className="text-[11px] bg-blue-50 text-blue-800 font-semibold px-2.5 py-0.5 rounded-full border border-blue-200">
                Official Schema
              </span>
            </div>

            {/* Step 1: Resolution Metadata */}
            <div className="space-y-4">
              <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider bg-blue-50/70 p-2 rounded border border-blue-100">
                Step 1: Resolution Metadata
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Administrative Department</label>
                  <input
                    type="text"
                    value={formData.department}
                    onChange={(e) => setFormData({ ...formData, department: e.target.value })}
                    required
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Official GR Ref Number</label>
                  <input
                    type="text"
                    value={formData.gr_ref_number}
                    onChange={(e) => setFormData({ ...formData, gr_ref_number: e.target.value })}
                    required
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20 font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Subject (विषय)</label>
                <textarea
                  rows={2}
                  value={formData.subject}
                  onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Gazette Date</label>
                  <input
                    type="text"
                    value={formData.gazette_date}
                    onChange={(e) => setFormData({ ...formData, gazette_date: e.target.value })}
                    required
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Draft Language</label>
                  <select
                    value={formData.draft_language}
                    onChange={(e) => setFormData({ ...formData, draft_language: e.target.value })}
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                  >
                    <option value="English">English</option>
                    <option value="Marathi">Marathi (मराठी)</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Step 2: Purpose & Preamble */}
            <div className="space-y-4">
              <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider bg-blue-50/70 p-2 rounded border border-blue-100">
                Step 2: Purpose & Preamble
              </h3>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Core Policy Objective</label>
                <textarea
                  rows={2}
                  value={formData.policy_objective}
                  onChange={(e) => setFormData({ ...formData, policy_objective: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Background / Preamble (प्रस्तावना)</label>
                <textarea
                  rows={3}
                  value={formData.preamble}
                  onChange={(e) => setFormData({ ...formData, preamble: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                />
              </div>
            </div>

            {/* Step 3: Beneficiaries & Eligibility */}
            <div className="space-y-4">
              <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider bg-blue-50/70 p-2 rounded border border-blue-100">
                Step 3: Beneficiaries & Eligibility
              </h3>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Target Beneficiaries</label>
                <input
                  type="text"
                  value={formData.target_beneficiaries}
                  onChange={(e) => setFormData({ ...formData, target_beneficiaries: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Eligibility Criteria</label>
                <input
                  type="text"
                  value={formData.eligibility_criteria}
                  onChange={(e) => setFormData({ ...formData, eligibility_criteria: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                />
              </div>
            </div>

            {/* Step 4: Financial Sanctions */}
            <div className="space-y-4">
              <div className="flex items-center justify-between bg-blue-50/70 p-2 rounded border border-blue-100">
                <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider">
                  Step 4: Financial Sanctions & Breakdown
                </h3>
                <label className="flex items-center space-x-2 text-xs font-semibold text-slate-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.include_financials}
                    onChange={(e) => setFormData({ ...formData, include_financials: e.target.checked })}
                    className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span>Include Financials</span>
                </label>
              </div>

              {formData.include_financials && (
                <div className="space-y-4 pl-2 border-l-2 border-blue-300">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-xs font-bold text-slate-700 mb-1">Total Sanction Amount (INR)</label>
                      <input
                        type="number"
                        value={formData.total_sanction_amount}
                        onChange={(e) => setFormData({ ...formData, total_sanction_amount: parseFloat(e.target.value) || 0 })}
                        className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-700 mb-1">Budget Head (लेखाशीर्ष)</label>
                      <input
                        type="text"
                        value={formData.budget_head}
                        onChange={(e) => setFormData({ ...formData, budget_head: e.target.value })}
                        className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20 font-mono"
                      />
                    </div>
                  </div>

                  {/* Breakdown Table Items */}
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-slate-700">
                      <span>Itemized Allocation Table</span>
                      <button
                        type="button"
                        onClick={handleAddBreakdownItem}
                        className="inline-flex items-center space-x-1 text-xs text-blue-700 hover:text-blue-800 font-semibold"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        <span>Add Row</span>
                      </button>
                    </div>

                    {(formData.breakdown_table || []).map((row, idx) => (
                      <div key={idx} className="flex items-center space-x-2">
                        <input
                          type="text"
                          value={row.item_name}
                          onChange={(e) => handleBreakdownChange(idx, 'item_name', e.target.value)}
                          placeholder="Particular / Item Name"
                          className="flex-1 bg-slate-50 border border-slate-300 rounded-md p-2 text-xs text-slate-900"
                        />
                        <input
                          type="number"
                          value={row.amount}
                          onChange={(e) => handleBreakdownChange(idx, 'amount', parseFloat(e.target.value) || 0)}
                          placeholder="Amount"
                          className="w-32 bg-slate-50 border border-slate-300 rounded-md p-2 text-xs text-slate-900"
                        />
                        <button
                          type="button"
                          onClick={() => handleRemoveBreakdownItem(idx)}
                          className="p-2 text-slate-400 hover:text-red-600 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Step 5: Government Order & Terms */}
            <div className="space-y-4">
              <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider bg-blue-50/70 p-2 rounded border border-blue-100">
                Step 5: Government Decision (शासन निर्णय)
              </h3>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Decision Order Text</label>
                <textarea
                  rows={3}
                  value={formData.decision_text}
                  onChange={(e) => setFormData({ ...formData, decision_text: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                />
              </div>
            </div>

            {/* Step 6: Signatory Details */}
            <div className="space-y-4">
              <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider bg-blue-50/70 p-2 rounded border border-blue-100">
                Step 6: Signatory & Governor Statement
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Signing Officer Name</label>
                  <input
                    type="text"
                    value={formData.officer_name}
                    onChange={(e) => setFormData({ ...formData, officer_name: e.target.value })}
                    required
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Signing Officer Designation</label>
                  <input
                    type="text"
                    value={formData.officer_designation}
                    onChange={(e) => setFormData({ ...formData, officer_designation: e.target.value })}
                    required
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Official Governor Statement</label>
                <input
                  type="text"
                  value={formData.governor_statement}
                  onChange={(e) => setFormData({ ...formData, governor_statement: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-600/20 font-semibold"
                />
              </div>
            </div>

            {/* Generate Button */}
            <div className="pt-4 border-t border-slate-200">
              <button
                type="submit"
                disabled={loading}
                className="w-full py-3.5 px-6 rounded-xl bg-orange-600 hover:bg-orange-500 text-white font-bold text-sm md:text-base transition-all shadow-lg hover:shadow-xl flex items-center justify-center space-x-2 disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Generating Gazette Draft & Scanning Conflicts...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-5 h-5" />
                    <span>Generate Official GR & Scan Policy Conflicts</span>
                  </>
                )}
              </button>
            </div>
          </form>
        </div>

        {/* Right: Live GR Preview & Conflict Analysis Panel */}
        <div className="lg:col-span-5 space-y-6">
          {/* Conflict Analysis Panel (Appears after backend response) */}
          {conflictReport && (
            <ConflictAnalysisPanel
              conflictReport={conflictReport}
              onResolve={handleResolveConflict}
              isResolving={resolving}
              onFinalize={handleFinalizeGR}
              showSaveButton={true}
            />
          )}

          {/* Live Gazette Preview Box */}
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div className="flex items-center space-x-2 text-slate-800 font-bold text-sm">
                <FileText className="w-4 h-4 text-blue-700" />
                <span>Live Gazette Document Preview</span>
              </div>
              <span className="px-2 py-0.5 rounded text-[10px] bg-slate-100 text-slate-600 font-mono">
                {formData.draft_language}
              </span>
            </div>

            {draftResponse?.structured_draft?.html_content ? (
              <div className="rounded-xl border border-slate-200 overflow-hidden shadow-inner bg-white">
                <iframe
                  srcDoc={draftResponse.structured_draft.html_content}
                  title="Live Gazette Document Preview"
                  className="w-full h-[600px] border-0"
                />
              </div>
            ) : draftResponse?.structured_draft?.full_content ? (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-5 font-serif text-xs md:text-sm text-slate-900 leading-relaxed whitespace-pre-wrap max-h-[500px] overflow-y-auto shadow-inner">
                {draftResponse.structured_draft.full_content}
              </div>
            ) : (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-8 text-center space-y-3">
                <FileText className="w-10 h-10 text-slate-300 mx-auto" />
                <p className="text-xs text-slate-500">
                  Fill in the 6-step Gazette form on the left and click <strong>Generate</strong> to render the live formatted document preview.
                </p>
              </div>
            )}

            {/* Finalization & Download Button */}
            {draftResponse && (
              <div className="pt-3 border-t border-slate-200 space-y-2">
                <button
                  onClick={handleFinalizeGR}
                  disabled={loading || (conflictReport?.has_conflicts ?? false)}
                  className="w-full py-3 rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-bold text-xs md:text-sm shadow-md transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
                >
                  <Download className="w-4 h-4" />
                  <span>Finalize & Download Gazette PDF</span>
                </button>
                {conflictReport?.has_conflicts && (
                  <p className="text-[11px] text-amber-800 text-center font-medium">
                    ⚠️ Policy conflicts must be resolved before finalization.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* PDF Viewer Modal */}
      <PDFViewerModal
        isOpen={isPdfModalOpen}
        onClose={() => setIsPdfModalOpen(false)}
        pdfUrl={finalizedPdfUrl}
        title={`Finalized GR - ${formData.gr_ref_number}`}
      />
    </div>
  );
};

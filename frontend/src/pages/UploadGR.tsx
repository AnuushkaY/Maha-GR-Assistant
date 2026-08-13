import React, { useState } from 'react';
import {
  UploadCloud,
  FileCheck,
  ShieldAlert,
  CheckCircle2,
  Eye,
  ArrowRight,
  RefreshCw,
  Check,
} from 'lucide-react';
import type { UploadGRRequest, UploadGRResponse, ConflictReport } from '../api/types';
import { apiService } from '../api/services';
import { ConflictAnalysisPanel } from '../components/conflict/ConflictAnalysisPanel';
import { PDFViewerModal } from '../components/common/PDFViewerModal';
import { useLanguage } from '../context/LanguageContext';

export const UploadGR: React.FC = () => {
  const { isMarathi } = useLanguage();

  const [metadata, setMetadata] = useState<UploadGRRequest>({
    department: 'Higher and Technical Education Department',
    gr_ref_number: 'GR-2026/UPLOAD-EXP-101',
    subject: 'uploaded Government Resolution for Financial Grant Sanction',
    gazette_date: '01 August, 2026',
  });

  const [step, setStep] = useState<
    'IDLE' | 'OCR_PROCESSING' | 'METADATA_EXTRACTED' | 'CONFLICT_CHECKING' | 'CONFLICT_PENDING' | 'VALIDATED' | 'SAVING' | 'SAVED'
  >('IDLE');

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadResponse, setUploadResponse] = useState<UploadGRResponse | null>(null);
  const [conflictReport, setConflictReport] = useState<ConflictReport | null>(null);
  const [resolving, setResolving] = useState(false);
  const [finalizedPdfUrl, setFinalizedPdfUrl] = useState<string | null>(null);
  const [isPdfModalOpen, setIsPdfModalOpen] = useState(false);

  const handleFileDrop = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setUploadFile(e.target.files[0]);
    }
  };

  // Step 1 - 5 Workflow Execution
  const handleUploadAndScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setStep('OCR_PROCESSING');

    // Simulate OCR & Metadata Extraction -> Then automatically invoke Conflict Detection BEFORE saving
    setTimeout(async () => {
      setStep('METADATA_EXTRACTED');

      setTimeout(async () => {
        setStep('CONFLICT_CHECKING');
        try {
          // Call backend POST /conflict/upload
          const response = await apiService.uploadGRConflict(metadata);
          setUploadResponse(response);
          setConflictReport(response.conflict_report);

          if (response.conflict_report && response.conflict_report.has_conflicts) {
            setStep('CONFLICT_PENDING');
          } else {
            setStep('VALIDATED');
          }
        } catch (error) {
          console.error('Error during upload conflict scan:', error);
          alert('Upload failed during conflict verification.');
          setStep('IDLE');
        }
      }, 1000);
    }, 1200);
  };

  // Step 6: Conflict Resolution
  const handleResolveConflict = async (
    option: 'DEPRECATE_EXISTING' | 'EDIT_DRAFT' | 'REJECT_UPLOAD',
    existingGrId?: string
  ) => {
    if (!uploadResponse?.draft_id) return;
    setResolving(true);

    try {
      await apiService.resolveConflict({
        draft_id: uploadResponse.draft_id,
        resolution_option: option,
        existing_gr_id: existingGrId,
      });

      if (option === 'DEPRECATE_EXISTING') {
        setConflictReport({
          has_conflicts: false,
          conflict_count: 0,
          summary: 'Conflict resolved by choosing to deprecate the existing GR.',
          conflicts: [],
          missing_information: [],
          warnings: [],
        });
        setStep('VALIDATED');
      } else if (option === 'REJECT_UPLOAD') {
        setStep('IDLE');
        alert('Upload document rejected.');
      } else if (option === 'EDIT_DRAFT') {
        setStep('METADATA_EXTRACTED');
      }
    } catch (error) {
      console.error('Error resolving conflict:', error);
      alert('Failed to resolve conflict.');
    } finally {
      setResolving(false);
    }
  };

  // Step 7 - 10: Save GR into Database & Generate Embeddings
  const handleSaveAndIndexGR = async () => {
    if (!uploadResponse?.structured_draft) return;
    setStep('SAVING');

    try {
      const response = await apiService.finalizeDraftGR({
        draft_id: uploadResponse.draft_id,
        structured_draft: uploadResponse.structured_draft,
      });

      setFinalizedPdfUrl(response.pdf_url);
      setStep('SAVED');
    } catch (error) {
      console.error('Error saving GR:', error);
      alert('Failed to save GR into database.');
      setStep('VALIDATED');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Page Header */}
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center space-x-3">
          <UploadCloud className="w-8 h-8 text-blue-700" />
          <span>{isMarathi ? 'शासन निर्णय अपलोड व ओसीआर प्रणाली' : 'Official Upload & Conflict Scanner'}</span>
        </h1>
        <p className="text-slate-500 text-xs md:text-sm mt-1">
          Scans uploaded PDFs via OCR, extracts metadata, verifies policy conflict rules BEFORE saving into ChromaDB.
        </p>
      </div>

      {/* Progress Workflow Tracker Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs overflow-x-auto">
        <div className="flex items-center justify-between min-w-[650px] text-xs">
          {[
            { id: '1. Upload PDF', status: step !== 'IDLE' },
            { id: '2. OCR Processing', status: ['METADATA_EXTRACTED', 'CONFLICT_CHECKING', 'CONFLICT_PENDING', 'VALIDATED', 'SAVING', 'SAVED'].includes(step) },
            { id: '3. Metadata', status: ['CONFLICT_CHECKING', 'CONFLICT_PENDING', 'VALIDATED', 'SAVING', 'SAVED'].includes(step) },
            { id: '4. Conflict Scan', status: ['CONFLICT_PENDING', 'VALIDATED', 'SAVING', 'SAVED'].includes(step) },
            { id: '5. Save & Index', status: step === 'SAVED' },
          ].map((item, idx) => (
            <div key={idx} className="flex items-center space-x-2">
              <div
                className={`w-6 h-6 rounded-full flex items-center justify-center font-bold text-[10px] ${
                  item.status ? 'bg-emerald-600 text-white' : 'bg-slate-200 text-slate-600'
                }`}
              >
                {item.status ? '✓' : idx + 1}
              </div>
              <span className={`font-semibold ${item.status ? 'text-slate-900' : 'text-slate-400'}`}>{item.id}</span>
              {idx < 4 && <ArrowRight className="w-3.5 h-3.5 text-slate-300 ml-2" />}
            </div>
          ))}
        </div>
      </div>

      {/* Form & Scanner Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Form Column */}
        <div className="lg:col-span-6 space-y-6">
          <form onSubmit={handleUploadAndScan} className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Upload Specifications</span>
              <span className="text-[11px] bg-emerald-50 text-emerald-800 font-semibold px-2.5 py-0.5 rounded-full border border-emerald-200">
                OCR Verification
              </span>
            </div>

            {/* Drop Zone */}
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-2">Select Government Resolution PDF</label>
              <div className="border-2 border-dashed border-slate-300 hover:border-blue-600 rounded-2xl p-6 text-center bg-slate-50 hover:bg-blue-50/40 transition-all cursor-pointer">
                <input
                  type="file"
                  accept=".pdf"
                  onChange={handleFileDrop}
                  className="hidden"
                  id="gr-file-upload"
                />
                <label htmlFor="gr-file-upload" className="cursor-pointer space-y-2 block">
                  <UploadCloud className="w-10 h-10 text-blue-700 mx-auto" />
                  <p className="text-xs font-bold text-slate-800">
                    {uploadFile ? uploadFile.name : 'Click to browse or drop Government Resolution PDF here'}
                  </p>
                  <p className="text-[11px] text-slate-500">Supports PDF format up to 25MB</p>
                </label>
              </div>
            </div>

            {/* Metadata inputs */}
            <div className="space-y-4 pt-2 border-t border-slate-100">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Administrative Department</label>
                <input
                  type="text"
                  value={metadata.department}
                  onChange={(e) => setMetadata({ ...metadata, department: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Official GR Reference Number</label>
                <input
                  type="text"
                  value={metadata.gr_ref_number}
                  onChange={(e) => setMetadata({ ...metadata, gr_ref_number: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900 font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Subject (विषय)</label>
                <textarea
                  rows={2}
                  value={metadata.subject}
                  onChange={(e) => setMetadata({ ...metadata, subject: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Gazette Date</label>
                <input
                  type="text"
                  value={metadata.gazette_date}
                  onChange={(e) => setMetadata({ ...metadata, gazette_date: e.target.value })}
                  required
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5 text-xs md:text-sm text-slate-900"
                />
              </div>
            </div>

            {/* Upload & Scan Button */}
            <button
              type="submit"
              disabled={['OCR_PROCESSING', 'METADATA_EXTRACTED', 'CONFLICT_CHECKING', 'SAVING'].includes(step)}
              className="w-full py-3.5 px-6 rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-bold text-sm transition-all shadow-md flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              {['OCR_PROCESSING', 'CONFLICT_CHECKING'].includes(step) ? (
                <>
                  <RefreshCw className="w-5 h-5 animate-spin" />
                  <span>
                    {step === 'OCR_PROCESSING' ? 'Processing OCR & Text Extraction...' : 'Running Conflict Detection Scan...'}
                  </span>
                </>
              ) : (
                <>
                  <ShieldAlert className="w-5 h-5" />
                  <span>Execute OCR & Pre-Save Conflict Check</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Conflict Detection & Pre-Save Validation Column */}
        <div className="lg:col-span-6 space-y-6">
          {/* Conflict Analysis Panel (BEFORE Save) */}
          {conflictReport && (
            <ConflictAnalysisPanel
              conflictReport={conflictReport}
              onResolve={handleResolveConflict}
              isResolving={resolving}
              onFinalize={handleSaveAndIndexGR}
              showSaveButton={step === 'VALIDATED'}
            />
          )}

          {/* Validation Ready Box */}
          {['VALIDATED', 'SAVING'].includes(step) && (
            <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 text-center space-y-4 shadow-sm">
              <div className="w-12 h-12 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto">
                <CheckCircle2 className="w-8 h-8" />
              </div>
              <div className="space-y-1">
                <h3 className="text-lg font-bold text-emerald-900">Pre-Save Validation Successful</h3>
                <p className="text-xs text-emerald-700">
                  No policy conflicts remain. You can now permanently store this GR in the database and generate vector embeddings.
                </p>
              </div>
              <button
                onClick={handleSaveAndIndexGR}
                disabled={step === 'SAVING'}
                className="w-full py-3.5 px-6 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-sm shadow-md transition-all flex items-center justify-center space-x-2"
              >
                {step === 'SAVING' ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Indexing Chunks & Saving into Database...</span>
                  </>
                ) : (
                  <>
                    <Check className="w-4 h-4" />
                    <span>Save GR & Generate Embeddings</span>
                  </>
                )}
              </button>
            </div>
          )}

          {/* Upload Completion Box */}
          {step === 'SAVED' && (
            <div className="bg-white border border-slate-200 rounded-2xl p-6 text-center space-y-4 shadow-lg animate-in fade-in">
              <div className="w-12 h-12 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center mx-auto">
                <FileCheck className="w-7 h-7" />
              </div>
              <div className="space-y-1">
                <h3 className="text-xl font-black text-slate-900">Upload & Indexing Complete!</h3>
                <p className="text-xs text-slate-600">
                  The Government Resolution has been assigned an active status, saved into the registry, and indexed into ChromaDB.
                </p>
              </div>

              {finalizedPdfUrl && (
                <div className="pt-3 border-t border-slate-100 flex items-center justify-center space-x-3">
                  <button
                    onClick={() => setIsPdfModalOpen(true)}
                    className="inline-flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition-colors"
                  >
                    <Eye className="w-4 h-4" />
                    <span>Preview Document PDF</span>
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* PDF Viewer Modal */}
      <PDFViewerModal
        isOpen={isPdfModalOpen}
        onClose={() => setIsPdfModalOpen(false)}
        pdfUrl={finalizedPdfUrl}
        title={`Uploaded GR - ${metadata.gr_ref_number}`}
      />
    </div>
  );
};

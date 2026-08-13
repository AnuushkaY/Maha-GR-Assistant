import React from 'react';
import { AlertTriangle, CheckCircle2, ShieldAlert, FileText, ArrowRight, Check, XCircle, RotateCcw } from 'lucide-react';
import type { ConflictReport } from '../../api/types';

interface ConflictAnalysisPanelProps {
  conflictReport: ConflictReport | null | undefined;
  onResolve: (option: 'DEPRECATE_EXISTING' | 'EDIT_DRAFT' | 'REJECT_UPLOAD', existingGrId?: string) => void;
  isResolving?: boolean;
  onFinalize?: () => void;
  showSaveButton?: boolean;
}

export const ConflictAnalysisPanel: React.FC<ConflictAnalysisPanelProps> = ({
  conflictReport,
  onResolve,
  isResolving = false,
  onFinalize,
  showSaveButton = false,
}) => {
  if (!conflictReport) return null;

  const { has_conflicts, conflict_count, summary, conflicts, warnings } = conflictReport;

  if (!has_conflicts || conflict_count === 0) {
    return (
      <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-5 shadow-sm space-y-4 animate-in fade-in duration-300">
        <div className="flex items-start space-x-3">
          <div className="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-600 shrink-0">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <h4 className="font-semibold text-emerald-900 text-base">No Policy Conflicts Detected</h4>
            <p className="text-emerald-700 text-sm mt-1">{summary || 'This GR is verified against all active Maharashtra Government Resolutions and is ready to be saved/finalized.'}</p>
          </div>
        </div>

        {showSaveButton && onFinalize && (
          <div className="pt-2 flex justify-end">
            <button
              onClick={onFinalize}
              className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-sm shadow-md transition-all hover:shadow-lg"
            >
              <Check className="w-4 h-4" />
              <span>Save & Index Government Resolution</span>
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="bg-amber-50/70 border border-amber-200 rounded-xl p-5 shadow-md space-y-5 animate-in fade-in duration-300">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-amber-200 pb-3">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-700">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h4 className="font-bold text-amber-900 text-base">AI Conflict Analysis Panel</h4>
              <span className="px-2.5 py-0.5 rounded-full bg-amber-200 text-amber-900 text-xs font-bold">
                {conflict_count} Conflict{conflict_count > 1 ? 's' : ''} Detected
              </span>
            </div>
            <p className="text-xs text-amber-800 mt-0.5">Verified against existing Maharashtra Government Resolutions</p>
          </div>
        </div>
      </div>

      {/* Summary */}
      <div className="bg-white/80 border border-amber-200/80 rounded-lg p-3.5 text-xs md:text-sm text-slate-800 leading-relaxed shadow-xs">
        <strong className="text-amber-900">Summary Analysis: </strong> {summary}
      </div>

      {/* Conflicts List */}
      <div className="space-y-4">
        {conflicts.map((conflict, idx) => (
          <div
            key={conflict.conflict_id || idx}
            className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden"
          >
            {/* Conflict Item Header */}
            <div className="bg-slate-100/80 px-4 py-2.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center space-x-2 font-medium text-slate-700">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                <span>{conflict.type || 'Policy Contradiction'}</span>
                <span className="text-slate-400">•</span>
                <span className="font-mono text-slate-600">{conflict.conflict_id}</span>
              </div>
              <div className="flex items-center space-x-2">
                <span
                  className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                    conflict.severity === 'High' || conflict.severity === 'HIGH'
                      ? 'bg-red-100 text-red-800 border border-red-200'
                      : 'bg-amber-100 text-amber-800 border border-amber-200'
                  }`}
                >
                  {conflict.severity} Severity
                </span>
                {conflict.confidence && (
                  <span className="text-slate-500 font-mono text-[11px]">
                    Confidence: {(conflict.confidence * 100).toFixed(0)}%
                  </span>
                )}
              </div>
            </div>

            {/* Conflict Detail Body */}
            <div className="p-4 space-y-3.5 text-xs md:text-sm">
              <div className="flex items-center space-x-2 text-xs font-semibold text-slate-800 bg-slate-50 p-2 rounded border border-slate-100">
                <FileText className="w-4 h-4 text-slate-500" />
                <span>Conflicting Existing GR:</span>
                <span className="font-mono text-blue-800">{conflict.existing_gr_id || conflict.existing_document}</span>
                <span className="text-slate-400">({conflict.existing_department})</span>
              </div>

              {/* Clause Comparison Table */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="bg-red-50/50 border border-red-200 rounded-md p-3">
                  <div className="text-xs font-bold text-red-900 mb-1 flex items-center justify-between">
                    <span>Existing Active Clause</span>
                    <span className="font-mono text-[10px] text-red-600">{conflict.existing_gr_id}</span>
                  </div>
                  <p className="text-xs text-red-800 italic leading-relaxed">"{conflict.existing_clause}"</p>
                </div>

                <div className="bg-amber-50/50 border border-amber-200 rounded-md p-3">
                  <div className="text-xs font-bold text-amber-900 mb-1">New Draft Clause</div>
                  <p className="text-xs text-amber-800 italic leading-relaxed">"{conflict.new_clause}"</p>
                </div>
              </div>

              {/* Reason & Resolution Recommendation */}
              <div className="space-y-1.5 pt-1">
                <p className="text-xs text-slate-700">
                  <strong className="text-slate-900">Reason: </strong> {conflict.reason}
                </p>
                {conflict.recommended_resolution && (
                  <p className="text-xs text-blue-900 bg-blue-50/60 border border-blue-100 p-2.5 rounded">
                    <strong className="text-blue-950">Recommended Resolution: </strong> {conflict.recommended_resolution}
                  </p>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Warnings if any */}
      {warnings && warnings.length > 0 && (
        <div className="text-xs bg-amber-100/60 border border-amber-200 p-3 rounded-lg text-amber-900">
          <strong>System Notes:</strong> {warnings.join(' | ')}
        </div>
      )}

      {/* Resolution Actions */}
      <div className="border-t border-amber-200 pt-4 flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs text-amber-900 font-semibold">
          Select Resolution Action to Proceed:
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => onResolve('EDIT_DRAFT')}
            disabled={isResolving}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-medium transition-colors shadow-xs"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Edit Draft Clauses</span>
          </button>

          <button
            onClick={() => onResolve('REJECT_UPLOAD')}
            disabled={isResolving}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-red-50 border border-red-200 hover:bg-red-100 text-red-700 text-xs font-medium transition-colors shadow-xs"
          >
            <XCircle className="w-3.5 h-3.5" />
            <span>Reject Document</span>
          </button>

          <button
            onClick={() => onResolve('DEPRECATE_EXISTING', conflicts[0]?.existing_gr_id)}
            disabled={isResolving}
            className="inline-flex items-center space-x-1.5 px-4 py-2 rounded-lg bg-orange-600 hover:bg-orange-700 text-white text-xs font-semibold shadow-sm hover:shadow transition-all"
          >
            <ArrowRight className="w-3.5 h-3.5" />
            <span>Deprecate Existing & Override</span>
          </button>
        </div>
      </div>
    </div>
  );
};

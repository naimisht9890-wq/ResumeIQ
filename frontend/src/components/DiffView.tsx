"use client";

import React from "react";
import { TailoredChange } from "../lib/apiClient";
import { Check, X, ShieldCheck, Sparkles } from "lucide-react";

interface Props {
  changes: TailoredChange[];
  warnings?: string[];
  decisions: Record<number, "accepted" | "rejected" | "pending">;
  onDecision: (index: number, decision: "accepted" | "rejected") => void;
}

export const DiffView: React.FC<Props> = ({ changes, warnings = [], decisions, onDecision }) => {
  if (!changes || changes.length === 0) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-slate-300">
        <div className="text-center">
          <Sparkles className="w-8 h-8 text-blue-400 mx-auto mb-2 opacity-60" />
          <p className="font-medium text-slate-200">No safe wording suggestions were generated</p>
          <p className="text-xs mt-1 text-slate-400">This does not mean the resume fully matches the job. Check the ATS scores and the guidance below.</p>
        </div>
        {warnings.length > 0 && (
          <ul className="mt-5 list-disc space-y-2 rounded-xl border border-amber-800 bg-amber-950/30 p-4 pl-9 text-sm text-amber-200">
            {warnings.map((warning, index) => <li key={index}>{warning}</li>)}
          </ul>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {warnings.length > 0 && (
        <ul className="list-disc space-y-2 rounded-xl border border-amber-800 bg-amber-950/30 p-4 pl-9 text-sm text-amber-200">
          {warnings.map((warning, index) => <li key={index}>{warning}</li>)}
        </ul>
      )}
      <div className="flex items-center justify-between text-xs text-slate-400 px-1">
        <span>Suggested Tailored Revisions ({changes.length})</span>
        <span className="text-emerald-400 font-medium flex items-center gap-1">
          <ShieldCheck className="w-3.5 h-3.5" /> Grounded in Original Resume
        </span>
      </div>

      <div className="space-y-4">
        {changes.map((change, idx) => {
          const decision = decisions[idx] || "pending";
          return (
            <div
              key={idx}
              className={`bg-slate-900 border rounded-2xl p-5 shadow-lg transition-all ${
                decision === "accepted"
                  ? "border-emerald-500/50 bg-emerald-950/10"
                  : decision === "rejected"
                  ? "border-rose-500/30 opacity-60"
                  : "border-slate-800 hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between mb-3">
                <span className="text-[10px] font-bold uppercase tracking-wider bg-slate-800 text-blue-400 px-2 py-0.5 rounded border border-slate-700">
                  {change.section}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => onDecision(idx, "rejected")}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold flex items-center gap-1 transition ${
                      decision === "rejected"
                        ? "bg-rose-900/60 text-rose-200 border border-rose-700"
                        : "bg-slate-800 hover:bg-slate-700 text-slate-300"
                    }`}
                  >
                    <X className="w-3.5 h-3.5 text-rose-400" />
                    Reject
                  </button>
                  <button
                    onClick={() => onDecision(idx, "accepted")}
                    className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center gap-1 transition ${
                      decision === "accepted"
                        ? "bg-emerald-600 text-white shadow-lg shadow-emerald-900/40"
                        : "bg-blue-600 hover:bg-blue-500 text-white"
                    }`}
                  >
                    <Check className="w-3.5 h-3.5" />
                    Accept
                  </button>
                </div>
              </div>

              {/* Side by side diff */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                {/* Original */}
                <div className="bg-rose-950/20 border border-rose-900/30 p-3 rounded-xl">
                  <span className="text-[10px] uppercase font-bold text-rose-400 block mb-1">Original Text</span>
                  <p className="text-slate-300 leading-relaxed line-through decoration-rose-500/50">{change.original_text}</p>
                </div>

                {/* Suggested */}
                <div className="bg-emerald-950/20 border border-emerald-900/40 p-3 rounded-xl">
                  <span className="text-[10px] uppercase font-bold text-emerald-400 block mb-1">Tailored Revision</span>
                  <p className="text-slate-100 font-medium leading-relaxed">{change.suggested_text}</p>
                </div>
              </div>

              {/* Rationale */}
              <div className="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center gap-2 text-xs text-slate-400">
                <span className="text-slate-500 font-semibold">Rationale:</span>
                <span>{change.reason}</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

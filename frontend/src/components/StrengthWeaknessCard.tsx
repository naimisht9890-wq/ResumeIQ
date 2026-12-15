"use client";

import React from "react";
import { StrengthsWeaknessesResult } from "../lib/apiClient";
import { CheckCircle2, AlertCircle, Sparkles, BookOpen } from "lucide-react";

interface Props {
  data: StrengthsWeaknessesResult;
}

export const StrengthWeaknessCard: React.FC<Props> = ({ data }) => {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Strengths Column */}
        <div className="bg-slate-900 border border-emerald-950/60 rounded-2xl p-6 shadow-xl">
          <div className="flex items-center gap-2 mb-4 text-emerald-400">
            <CheckCircle2 className="w-5 h-5" />
            <h3 className="font-bold text-lg text-slate-100">Key Strengths ({data.strengths.length})</h3>
          </div>
          {data.strengths.length === 0 ? (
            <p className="text-sm text-slate-400 italic">No notable strengths identified.</p>
          ) : (
            <div className="space-y-3">
              {data.strengths.map((s, idx) => (
                <div key={idx} className="bg-emerald-950/20 border border-emerald-900/40 rounded-xl p-3.5">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider bg-emerald-900/50 text-emerald-300 px-2 py-0.5 rounded">
                      {s.section}
                    </span>
                    <span className="text-sm font-semibold text-slate-100">{s.point}</span>
                  </div>
                  {s.evidence && (
                    <p className="text-xs text-slate-300 mt-1.5 bg-slate-900/60 p-2 rounded border border-slate-800 font-mono">
                      <span className="text-emerald-400 font-sans font-semibold">Evidence: </span>
                      {s.evidence}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Weaknesses / Gaps Column */}
        <div className="bg-slate-900 border border-amber-950/60 rounded-2xl p-6 shadow-xl">
          <div className="flex items-center gap-2 mb-4 text-amber-400">
            <AlertCircle className="w-5 h-5" />
            <h3 className="font-bold text-lg text-slate-100">Areas for Improvement ({data.weaknesses.length})</h3>
          </div>
          {data.weaknesses.length === 0 ? (
            <p className="text-sm text-slate-400 italic">No major gaps identified!</p>
          ) : (
            <div className="space-y-3">
              {data.weaknesses.map((w, idx) => (
                <div key={idx} className="bg-amber-950/20 border border-amber-900/40 rounded-xl p-3.5">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider bg-amber-900/50 text-amber-300 px-2 py-0.5 rounded">
                      {w.section}
                    </span>
                    <span className="text-sm font-semibold text-slate-100">{w.point}</span>
                  </div>
                  {w.suggestion && (
                    <p className="text-xs text-slate-300 mt-1.5 bg-slate-900/60 p-2 rounded border border-slate-800">
                      <span className="text-amber-400 font-semibold flex items-center gap-1 mb-0.5">
                        <Sparkles className="w-3 h-3" /> Recommendation:
                      </span>
                      {w.suggestion}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Citations section */}
      {data.citations && data.citations.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4">
          <div className="flex items-center gap-2 text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
            <BookOpen className="w-3.5 h-3.5 text-blue-400" />
            RAG Best Practice Rules Citing This Feedback
          </div>
          <div className="space-y-1.5 max-h-32 overflow-y-auto">
            {data.citations.map((c, i) => (
              <div key={i} className="text-xs text-slate-400 bg-slate-800/40 p-2 rounded flex gap-2">
                <span className="font-mono text-[10px] text-blue-400 font-bold">[{c.rule_id}]</span>
                <span>{c.note}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

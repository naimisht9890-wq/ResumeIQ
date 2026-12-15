"use client";

import React, { useState } from "react";
import { CoverLetterResult } from "../lib/apiClient";
import { Copy, Check, Sparkles, RefreshCw } from "lucide-react";

interface Props {
  coverLetter: CoverLetterResult;
  tone: "formal" | "enthusiastic" | "concise";
  length: "short" | "standard" | "detailed";
  onToneChange: (tone: "formal" | "enthusiastic" | "concise") => void;
  onLengthChange: (length: "short" | "standard" | "detailed") => void;
  onRegenerate: () => void;
  isLoading?: boolean;
  onDraftChange: (draft: string) => void;
}

export const CoverLetterEditor: React.FC<Props> = ({
  coverLetter,
  tone,
  length,
  onToneChange,
  onLengthChange,
  onRegenerate,
  isLoading = false,
  onDraftChange,
}) => {
  const [copied, setCopied] = useState(false);
  const draftText = coverLetter.draft;

  const handleCopy = () => {
    navigator.clipboard.writeText(draftText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-6">
      {/* Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
        {/* Tone Selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-400">Tone:</span>
          {(["formal", "enthusiastic", "concise"] as const).map((t) => (
            <button
              key={t}
              onClick={() => onToneChange(t)}
              className={`px-3 py-1 rounded-lg text-xs font-medium capitalize transition ${
                tone === t
                  ? "bg-blue-600 text-white font-semibold"
                  : "bg-slate-800 text-slate-400 hover:text-slate-200"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {/* Length Selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-400">Length:</span>
          {(["short", "standard", "detailed"] as const).map((l) => (
            <button
              key={l}
              onClick={() => onLengthChange(l)}
              className={`px-3 py-1 rounded-lg text-xs font-medium capitalize transition ${
                length === l
                  ? "bg-indigo-600 text-white font-semibold"
                  : "bg-slate-800 text-slate-400 hover:text-slate-200"
              }`}
            >
              {l}
            </button>
          ))}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 ml-auto">
          <button
            onClick={onRegenerate}
            disabled={isLoading}
            className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium flex items-center gap-1.5 transition disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? "animate-spin text-blue-400" : ""}`} />
            Regenerate
          </button>
          <button
            onClick={handleCopy}
            className="px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold flex items-center gap-1.5 transition shadow-lg shadow-blue-900/30"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-300" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? "Copied!" : "Copy Draft"}
          </button>
        </div>
      </div>

      {/* Editable Text Area */}
      {coverLetter.warnings.length > 0 && (
        <div role="alert" className="rounded-xl border border-amber-800 bg-amber-950/30 p-4 text-sm text-amber-200">
          <p className="mb-2 font-semibold">Please review this draft</p>
          <ul className="list-disc space-y-1 pl-5">
            {coverLetter.warnings.map((warning, index) => <li key={index}>{warning}</li>)}
          </ul>
        </div>
      )}

      <div>
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
          Cover Letter Draft (Editable)
        </label>
        <textarea
          value={draftText}
          onChange={(e) => {
            onDraftChange(e.target.value);
          }}
          rows={12}
          className="w-full bg-slate-950/80 border border-slate-800 rounded-xl p-4 text-sm text-slate-200 leading-relaxed focus:outline-none focus:border-blue-500 font-sans resize-y"
        />
      </div>

      {/* Facts Used Badges */}
      {coverLetter.resume_facts_used && coverLetter.resume_facts_used.length > 0 && (
        <div className="bg-slate-950/40 rounded-xl p-3 border border-slate-800/60">
          <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400 flex items-center gap-1 mb-2">
            <Sparkles className="w-3.5 h-3.5" /> Resume Facts Reported by Generator:
          </span>
          <div className="flex flex-wrap gap-1.5">
            {coverLetter.resume_facts_used.map((fact, i) => (
              <span key={i} className="text-xs bg-emerald-950/40 text-emerald-300 border border-emerald-900/50 px-2 py-0.5 rounded-md font-mono">
                {fact}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

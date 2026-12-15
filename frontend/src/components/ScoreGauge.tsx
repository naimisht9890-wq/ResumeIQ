"use client";

import React from "react";
import { ATSScoreResult } from "../lib/apiClient";
import { Award, Info, BookOpen } from "lucide-react";

interface ScoreGaugeProps {
  score: ATSScoreResult;
}

export const ScoreGauge: React.FC<ScoreGaugeProps> = ({ score }) => {
  const overall = Math.round(score.overall);
  const circumference = 2 * Math.PI * 52;
  const strokeDashoffset = circumference - (overall / 100) * circumference;

  let color = "#ef4444";
  let label = "Needs Optimization";
  if (overall >= 80) {
    color = "#10b981";
    label = "Strong Overall Score";
  } else if (overall >= 60) {
    color = "#3b82f6";
    label = "Moderate Overall Score";
  } else if (overall >= 40) {
    color = "#f59e0b";
    label = "Fair Match";
  }

  const subscores = [
    { name: "Format Compliance", weight: "25%", score: score.breakdown.format_compliance, desc: "Single column, parseable layout, system fonts" },
    { name: "Keyword & Skill Match", weight: "30%", score: score.breakdown.keyword_match, desc: "Share of required and preferred job skills evidenced in the resume" },
    { name: "Bullet Quantification", weight: "20%", score: score.breakdown.quantification, desc: "Bullets that combine measurable results with action or impact" },
    { name: "Section Completeness", weight: "15%", score: score.breakdown.section_completeness, desc: "Contact, Experience, Skills, Education" },
    { name: "Seniority & Readability", weight: "10%", score: score.breakdown.readability, desc: "Brevity, page-length norms, bullet flow" },
  ];

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl text-slate-100">
      <div className="flex flex-col md:flex-row items-center gap-8 border-b border-slate-800/80 pb-6 mb-6">
        {/* Radial Gauge */}
        <div className="relative flex items-center justify-center">
          <svg className="w-36 h-36 transform -rotate-90">
            <circle
              cx="72"
              cy="72"
              r="52"
              stroke="#1e293b"
              strokeWidth="10"
              fill="transparent"
            />
            <circle
              cx="72"
              cy="72"
              r="52"
              stroke={color}
              strokeWidth="10"
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
              strokeLinecap="round"
              fill="transparent"
              className="transition-all duration-1000 ease-out"
            />
          </svg>
          <div className="absolute flex flex-col items-center justify-center">
            <span className="text-4xl font-black tracking-tight" style={{ color }}>
              {overall}
            </span>
            <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold">/ 100</span>
          </div>
        </div>

        {/* Overview Stats */}
        <div className="flex-1 text-center md:text-left">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wider mb-2" style={{ backgroundColor: `${color}20`, color }}>
            <Award className="w-3.5 h-3.5" />
            {label}
          </div>
          <h3 className="text-2xl font-bold text-white mb-1">ATS Compatibility Score</h3>
          <p className="text-sm text-slate-400 max-w-md">
            This is a weighted average across five dimensions. A moderate overall score can still include serious gaps in individual areas; use the breakdown below to prioritize improvements.
          </p>
        </div>
      </div>

      {/* Sub-Score Breakdown Bars */}
      <h4 className="text-xs uppercase tracking-wider text-slate-400 font-bold mb-4 flex items-center gap-2">
        <Info className="w-4 h-4 text-blue-400" /> Sub-Score Evaluation Breakdown
      </h4>
      <div className="space-y-4">
        {subscores.map((sub, i) => (
          <div key={i} className="bg-slate-800/40 rounded-xl p-3 border border-slate-800/60">
            <div className="flex justify-between items-center mb-1.5 text-xs">
              <span className="font-semibold text-slate-200">
                {sub.name} <span className="text-slate-500 font-normal">({sub.weight})</span>
              </span>
              <span className="font-mono font-bold text-slate-100">{Math.round(sub.score)}%</span>
            </div>
            <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-700"
                style={{
                  width: `${Math.min(100, Math.max(0, sub.score))}%`,
                  backgroundColor: sub.score >= 80 ? "#10b981" : sub.score >= 50 ? "#3b82f6" : "#f59e0b",
                }}
              />
            </div>
            <p className="text-[11px] text-slate-400 mt-1">{sub.desc}</p>
          </div>
        ))}
      </div>

      {/* Knowledge Base Citations */}
      {score.citations && score.citations.length > 0 && (
        <div className="mt-6 pt-4 border-t border-slate-800">
          <div className="flex items-center gap-2 text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
            <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
            Applied RAG Knowledge Rules ({score.citations.length})
          </div>
          <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
            {score.citations.map((c, i) => (
              <div key={i} className="text-xs text-slate-400 bg-slate-800/30 p-2 rounded border border-slate-800/50 flex gap-2">
                <span className="font-mono text-[10px] text-blue-400 shrink-0 font-bold">[{c.rule_id}]</span>
                <span className="leading-snug">{c.note}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

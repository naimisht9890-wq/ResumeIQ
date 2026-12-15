"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { StrengthsWeaknessesResult, fetchStrengthsWeaknesses, Resume, JobDescription } from "../../lib/apiClient";
import { StrengthWeaknessCard } from "../../components/StrengthWeaknessCard";
import { ArrowRight, Loader2, ArrowLeft } from "lucide-react";

export default function AnalysisPage() {
  const router = useRouter();
  const [data, setData] = useState<StrengthsWeaknessesResult | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const resumeStr = window.sessionStorage.getItem("resumeiq_active_resume");
    const jdStr = window.sessionStorage.getItem("resumeiq_active_jd");
    if (!resumeStr) {
      router.push("/upload");
      return;
    }
    const resume: Resume = JSON.parse(resumeStr);
    const jd: JobDescription | null = jdStr ? JSON.parse(jdStr) : null;

    fetchStrengthsWeaknesses(resume, jd)
      .then((res) => {
        setData(res);
        window.sessionStorage.setItem("resumeiq_active_critique", JSON.stringify(res));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load resume feedback."))
      .finally(() => setIsLoading(false));
  }, [router]);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="w-8 h-8 animate-spin text-emerald-400" />
        <p className="text-sm text-slate-400">Synthesizing grounded strengths and actionable improvement areas...</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white tracking-tight">Strengths & Weaknesses Analysis</h1>
        <p className="text-xs text-slate-400 mt-1">Section-by-section qualitative critique grounded in curated resume writing standards.</p>
      </div>

      {data && <StrengthWeaknessCard data={data} />}
      {error && <p role="alert" className="mt-5 rounded-xl border border-rose-800 bg-rose-950/30 p-4 text-sm text-rose-200">{error}</p>}

      <div className="mt-8 flex justify-between">
        <button
          onClick={() => router.push("/score")}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold flex items-center gap-1.5 transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Score
        </button>
        <button
          onClick={() => router.push("/tailor")}
          className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold flex items-center gap-2 transition shadow-lg shadow-blue-900/30"
        >
          Tailor Resume to JD <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

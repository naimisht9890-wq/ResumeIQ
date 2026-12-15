"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { TailorResumeResult, fetchTailoredResume, Resume, JobDescription } from "../../lib/apiClient";
import { DiffView } from "../../components/DiffView";
import { ArrowRight, Loader2, ArrowLeft } from "lucide-react";

export default function TailorPage() {
  const router = useRouter();
  const [data, setData] = useState<TailorResumeResult | null>(null);
  const [decisions, setDecisions] = useState<Record<number, "accepted" | "rejected" | "pending">>({});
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
    if (!jdStr) {
      window.setTimeout(() => {
        setError("Add a target job description before tailoring your resume.");
        setIsLoading(false);
      }, 0);
      return;
    }
    const jd: JobDescription = JSON.parse(jdStr);

    fetchTailoredResume(resume, jd)
      .then((res) => {
        setData(res);
        const initialDecisions: Record<number, "accepted" | "rejected" | "pending"> = {};
        res.changes.forEach((_, i) => { initialDecisions[i] = "pending"; });
        setDecisions(initialDecisions);
        window.sessionStorage.setItem("resumeiq_active_decisions", JSON.stringify(initialDecisions));
        window.sessionStorage.setItem("resumeiq_active_tailor", JSON.stringify(res));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not tailor the resume."))
      .finally(() => setIsLoading(false));
  }, [router]);

  const handleDecision = (index: number, decision: "accepted" | "rejected") => {
    setDecisions((prev) => {
      const next = { ...prev, [index]: decision };
      window.sessionStorage.setItem("resumeiq_active_decisions", JSON.stringify(next));
      return next;
    });
  };

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="w-8 h-8 animate-spin text-indigo-400" />
        <p className="text-sm text-slate-400">Performing skill gap analysis & generating grounded bullet rewrites...</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white tracking-tight">Resume Tailoring & Alignment</h1>
        <p className="text-xs text-slate-400 mt-1">
          Review side-by-side phrasing adjustments. You maintain 100% human-in-the-loop control over which suggestions to accept.
        </p>
      </div>

      {error && <p className="mb-5 rounded-xl border border-amber-800 bg-amber-950/30 p-4 text-sm text-amber-200">{error}</p>}

      {data && (
        <DiffView
          changes={data.changes}
          warnings={data.warnings}
          decisions={decisions}
          onDecision={handleDecision}
        />
      )}

      <div className="mt-8 flex justify-between">
        <button
          onClick={() => router.push("/analysis")}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold flex items-center gap-1.5 transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Analysis
        </button>
        <button
          onClick={() => router.push("/cover-letter")}
          className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold flex items-center gap-2 transition shadow-lg shadow-indigo-900/30"
        >
          Generate Cover Letter <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

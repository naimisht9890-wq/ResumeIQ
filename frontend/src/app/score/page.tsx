"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ATSScoreResult, fetchATSScore, Resume, JobDescription } from "../../lib/apiClient";
import { ScoreGauge } from "../../components/ScoreGauge";
import { ArrowRight, Loader2, ArrowLeft } from "lucide-react";

export default function ScorePage() {
  const router = useRouter();
  const [score, setScore] = useState<ATSScoreResult | null>(null);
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

    fetchATSScore(resume, jd)
      .then((data) => {
        setScore(data);
        window.sessionStorage.setItem("resumeiq_active_score", JSON.stringify(data));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not calculate the ATS score."))
      .finally(() => setIsLoading(false));
  }, [router]);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="w-8 h-8 animate-spin text-blue-400" />
        <p className="text-sm text-slate-400">Computing hybrid ATS score & retrieving knowledge rules...</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      {score && <ScoreGauge score={score} />}
      {error && <p role="alert" className="mt-5 rounded-xl border border-rose-800 bg-rose-950/30 p-4 text-sm text-rose-200">{error}</p>}

      <div className="mt-8 flex justify-between">
        <button
          onClick={() => router.push("/upload")}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold flex items-center gap-1.5 transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Upload
        </button>
        <button
          onClick={() => router.push("/analysis")}
          className="px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold flex items-center gap-2 transition shadow-lg shadow-blue-900/30"
        >
          View Strengths & Weaknesses <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

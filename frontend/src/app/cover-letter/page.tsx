"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CoverLetterResult, fetchCoverLetter, Resume, JobDescription } from "../../lib/apiClient";
import { CoverLetterEditor } from "../../components/CoverLetterEditor";
import { ArrowRight, Loader2, ArrowLeft } from "lucide-react";

export default function CoverLetterPage() {
  const router = useRouter();
  const [data, setData] = useState<CoverLetterResult | null>(null);
  const [tone, setTone] = useState<"formal" | "enthusiastic" | "concise">("formal");
  const [length, setLength] = useState<"short" | "standard" | "detailed">("standard");
  const [isLoading, setIsLoading] = useState(true);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [error, setError] = useState("");

  const loadCoverLetter = useCallback((t: "formal" | "enthusiastic" | "concise", l: "short" | "standard" | "detailed") => {
    const resumeStr = window.sessionStorage.getItem("resumeiq_active_resume");
    const jdStr = window.sessionStorage.getItem("resumeiq_active_jd");
    if (!resumeStr) {
      router.push("/upload");
      return;
    }
    const resume: Resume = JSON.parse(resumeStr);
    if (!jdStr) {
      setError("Add a target job description before generating a cover letter.");
      setIsLoading(false);
      setIsRegenerating(false);
      return;
    }
    const jd: JobDescription = JSON.parse(jdStr);

    fetchCoverLetter(resume, jd, t, l)
      .then((res) => {
        setData(res);
        window.sessionStorage.setItem("resumeiq_active_cover_letter", JSON.stringify(res));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not generate the cover letter."))
      .finally(() => {
        setIsLoading(false);
        setIsRegenerating(false);
      });
  }, [router]);

  useEffect(() => {
    const timer = window.setTimeout(() => loadCoverLetter("formal", "standard"), 0);
    return () => window.clearTimeout(timer);
  }, [loadCoverLetter]);

  const handleToneChange = (newTone: "formal" | "enthusiastic" | "concise") => {
    setTone(newTone);
    setIsRegenerating(true);
    loadCoverLetter(newTone, length);
  };

  const handleLengthChange = (newLength: "short" | "standard" | "detailed") => {
    setLength(newLength);
    setIsRegenerating(true);
    loadCoverLetter(tone, newLength);
  };

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <Loader2 className="w-8 h-8 animate-spin text-blue-400" />
        <p className="text-sm text-slate-400">Retrieving tone exemplars & composing tailored cover letter...</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white tracking-tight">AI Cover Letter Generator</h1>
        <p className="text-xs text-slate-400 mt-1">
          Personalized, tone-controlled cover letter grounded in your verified accomplishments.
        </p>
      </div>

      {error && <p className="mb-5 rounded-xl border border-amber-800 bg-amber-950/30 p-4 text-sm text-amber-200">{error}</p>}

      {data && (
        <CoverLetterEditor
          coverLetter={data}
          tone={tone}
          length={length}
          onToneChange={handleToneChange}
          onLengthChange={handleLengthChange}
          onRegenerate={() => {
            setIsRegenerating(true);
            loadCoverLetter(tone, length);
          }}
          onDraftChange={(draft) => {
            setData((previous) => previous ? { ...previous, draft } : previous);
            const saved = window.sessionStorage.getItem("resumeiq_active_cover_letter");
            if (saved) window.sessionStorage.setItem("resumeiq_active_cover_letter", JSON.stringify({ ...JSON.parse(saved), draft }));
          }}
          isLoading={isRegenerating}
        />
      )}

      <div className="mt-8 flex justify-between">
        <button
          onClick={() => router.push("/tailor")}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold flex items-center gap-1.5 transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Tailoring
        </button>
        <button
          onClick={() => router.push("/documents")}
          className="px-6 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold flex items-center gap-2 transition shadow-lg shadow-emerald-900/30"
        >
          Export & Preview Documents <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

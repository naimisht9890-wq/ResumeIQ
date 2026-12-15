"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Resume, TailorResumeResult, applyAcceptedChanges } from "../../lib/apiClient";
import { DocumentPreview } from "../../components/DocumentPreview";
import { ArrowLeft, RefreshCw } from "lucide-react";

export default function DocumentsPage() {
  const router = useRouter();
  const [resume, setResume] = useState<Resume | null>(null);
  const [finalResume, setFinalResume] = useState<Resume | null>(null);
  const [coverLetter, setCoverLetter] = useState<string | null>(null);

  useEffect(() => {
    const resumeStr = window.sessionStorage.getItem("resumeiq_active_resume");
    if (!resumeStr) {
      router.push("/upload");
      return;
    }
    const timer = window.setTimeout(() => {
      const parsedResume: Resume = JSON.parse(resumeStr);
      setResume(parsedResume);
      const tailorStr = window.sessionStorage.getItem("resumeiq_active_tailor");
      const decisionsStr = window.sessionStorage.getItem("resumeiq_active_decisions");
      const tailor: TailorResumeResult | null = tailorStr ? JSON.parse(tailorStr) : null;
      const decisions = decisionsStr ? JSON.parse(decisionsStr) : {};
      setFinalResume(applyAcceptedChanges(parsedResume, tailor?.changes ?? [], decisions));
      const coverLetterStr = window.sessionStorage.getItem("resumeiq_active_cover_letter");
      if (coverLetterStr) setCoverLetter(JSON.parse(coverLetterStr).draft ?? null);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [router]);

  if (!resume || !finalResume) return null;

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white tracking-tight">Generated Documents & Artifacts</h1>
        <p className="text-xs text-slate-400 mt-1">
          Download ATS-safe or human-facing visual PDF and DOCX files.
        </p>
      </div>

      <DocumentPreview resume={finalResume} coverLetter={coverLetter} />

      <div className="mt-8 flex justify-between">
        <button
          onClick={() => router.push("/cover-letter")}
          className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold flex items-center gap-1.5 transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Cover Letter
        </button>
        <button
          onClick={() => router.push("/upload")}
          className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold flex items-center gap-1.5 transition shadow-lg shadow-blue-900/30"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Start New Analysis
        </button>
      </div>
    </div>
  );
}

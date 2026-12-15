"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { uploadResumeFile, uploadJobDescription } from "../../lib/apiClient";
import { UploadCloud, FileText, Briefcase, ArrowRight, Loader2, Sparkles, CheckCircle2 } from "lucide-react";

export default function UploadPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [jdText, setJdText] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a resume file (PDF/DOCX/TXT).");
      return;
    }
    setError("");
    setIsLoading(true);
    try {
      const resume = await uploadResumeFile(file);
      window.sessionStorage.setItem("resumeiq_active_resume", JSON.stringify(resume));

      if (jdText.trim()) {
        const jd = await uploadJobDescription(jdText.trim());
        window.sessionStorage.setItem("resumeiq_active_jd", JSON.stringify(jd));
      } else {
        window.sessionStorage.removeItem("resumeiq_active_jd");
      }

      router.push("/score");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process resume upload.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto py-10 px-4">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-extrabold text-white tracking-tight">Upload Resume & Target Job</h1>
        <p className="text-sm text-slate-400 mt-2">
          Ingest your resume to receive ATS scoring, best-practice critique, tailoring suggestions, and custom cover letters.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Resume Upload Box */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-blue-400 font-semibold text-sm mb-3">
              <FileText className="w-4 h-4" /> 1. Upload Your Resume
            </div>
            <label className="border-2 border-dashed border-slate-700 hover:border-blue-500 rounded-xl p-8 flex flex-col items-center justify-center cursor-pointer transition bg-slate-950/40">
              <UploadCloud className="w-10 h-10 text-slate-400 mb-2" />
              <span className="text-xs font-semibold text-slate-200">
                {file ? file.name : "Click or drag resume file here"}
              </span>
              <span className="text-[11px] text-slate-500 mt-1">PDF, DOCX, or TXT up to 10MB</span>
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
            {file && (
              <div className="mt-3 flex items-center gap-2 text-xs text-emerald-400 font-medium">
                <CheckCircle2 className="w-4 h-4" /> Selected: {file.name} ({(file.size / 1024).toFixed(1)} KB)
              </div>
            )}
          </div>
        </div>

        {/* Job Description Box */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-indigo-400 font-semibold text-sm mb-3">
              <Briefcase className="w-4 h-4" /> 2. Target Job Description (Optional)
            </div>
            <textarea
              rows={8}
              value={jdText}
              onChange={(e) => setJdText(e.target.value)}
              placeholder="Paste the target job description or requirements here to enable keyword matching, skill gap diffing, and personalized tailoring..."
              className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3.5 text-xs text-slate-200 leading-relaxed focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="mt-4 p-3 bg-rose-950/40 border border-rose-800/60 rounded-xl text-xs text-rose-300 text-center">
          {error}
        </div>
      )}

      <div className="mt-8 text-center">
        <button
          onClick={handleUpload}
          disabled={isLoading || !file}
          className="px-8 py-3.5 rounded-xl bg-gradient-to-r from-blue-600 via-indigo-600 to-emerald-500 hover:opacity-95 text-white font-bold text-sm shadow-xl shadow-blue-900/30 transition flex items-center gap-2 mx-auto disabled:opacity-50"
        >
          {isLoading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" /> Ingesting & Analyzing...
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" /> Process Resume Intelligence <ArrowRight className="w-4 h-4" />
            </>
          )}
        </button>
      </div>
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { Resume, downloadRenderedCoverLetter, downloadRenderedResume } from "../lib/apiClient";
import { Download, FileText, Loader2 } from "lucide-react";

interface Props {
  resume: Resume;
  coverLetter?: string | null;
}

export const DocumentPreview: React.FC<Props> = ({ resume, coverLetter }) => {
  const [style, setStyle] = useState<"ats_safe" | "visual">("ats_safe");
  const [downloadingDocx, setDownloadingDocx] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [downloadingLetter, setDownloadingLetter] = useState(false);
  const [resumePreviewUrl, setResumePreviewUrl] = useState<string | null>(null);
  const [coverLetterPreviewUrl, setCoverLetterPreviewUrl] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let url: string | null = null;
    downloadRenderedResume(resume, "pdf", style)
      .then((blob) => {
        url = window.URL.createObjectURL(blob);
        if (active) setResumePreviewUrl(url);
        else window.URL.revokeObjectURL(url);
      })
      .catch((err) => console.error("Resume preview error:", err));
    return () => {
      active = false;
      if (url) window.URL.revokeObjectURL(url);
    };
  }, [resume, style]);

  useEffect(() => {
    let active = true;
    let url: string | null = null;
    if (!coverLetter) return;
    downloadRenderedCoverLetter(coverLetter, "pdf")
      .then((blob) => {
        url = window.URL.createObjectURL(blob);
        if (active) setCoverLetterPreviewUrl(url);
        else window.URL.revokeObjectURL(url);
      })
      .catch((err) => console.error("Cover letter preview error:", err));
    return () => {
      active = false;
      if (url) window.URL.revokeObjectURL(url);
    };
  }, [coverLetter]);

  const handleDownload = async (format: "pdf" | "docx") => {
    if (format === "pdf") setDownloadingPdf(true);
    else setDownloadingDocx(true);

    try {
      const blob = await downloadRenderedResume(resume, format, style);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Tailored_Resume.${format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error("Download error:", err);
    } finally {
      setDownloadingDocx(false);
      setDownloadingPdf(false);
    }
  };

  const handleCoverLetterDownload = async (format: "pdf" | "docx") => {
    if (!coverLetter) return;
    setDownloadingLetter(true);
    try {
      const blob = await downloadRenderedCoverLetter(coverLetter, format);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Cover_Letter.${format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error("Cover letter download error:", err);
    } finally {
      setDownloadingLetter(false);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-6">
      <div className="flex items-center justify-between border-b border-slate-800 pb-4">
        <div>
          <h3 className="font-bold text-lg text-slate-100 flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-400" />
            Rendered Resume Artifact
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">Preview and export an ATS-safe or visual resume.</p>
        </div>

        <div className="flex items-center gap-2">
          <select value={style} onChange={(event) => setStyle(event.target.value as "ats_safe" | "visual")} className="rounded-lg bg-slate-800 px-2 py-2 text-xs text-slate-200 border border-slate-700">
            <option value="ats_safe">ATS-safe</option>
            <option value="visual">Human-facing</option>
          </select>
          <button
            onClick={() => handleDownload("docx")}
            disabled={downloadingDocx}
            className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold flex items-center gap-1.5 transition border border-slate-700 disabled:opacity-50"
          >
            {downloadingDocx ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            Download DOCX
          </button>
          <button
            onClick={() => handleDownload("pdf")}
            disabled={downloadingPdf}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold flex items-center gap-1.5 transition shadow-lg shadow-blue-900/30 disabled:opacity-50"
          >
            {downloadingPdf ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            Download PDF
          </button>
        </div>
      </div>

      {coverLetter && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base text-slate-100">Cover Letter Preview</h3>
            <div className="flex gap-2">
              <button onClick={() => handleCoverLetterDownload("docx")} disabled={downloadingLetter} className="px-3 py-2 rounded-xl bg-slate-800 text-slate-200 text-xs font-semibold disabled:opacity-50">Download DOCX</button>
              <button onClick={() => handleCoverLetterDownload("pdf")} disabled={downloadingLetter} className="px-3 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold disabled:opacity-50">Download PDF</button>
            </div>
          </div>
          {coverLetterPreviewUrl ? (
            <iframe title="Cover letter PDF preview" src={coverLetterPreviewUrl} className="w-full h-[700px] rounded-xl border border-slate-800 bg-white" />
          ) : <p className="text-xs text-slate-400">Preparing cover letter preview…</p>}
        </section>
      )}

      {/* Structured Resume Content Preview */}
      {resumePreviewUrl ? (
        <iframe title="Rendered resume PDF preview" src={resumePreviewUrl} className="w-full h-[850px] rounded-xl border border-slate-800 bg-white" />
      ) : <p className="text-xs text-slate-400">Preparing resume preview…</p>}
      {/* Structured Resume Content Preview */}
      <div className="bg-slate-950 border border-slate-800/80 rounded-xl p-6 font-sans text-slate-300 text-xs max-h-[500px] overflow-y-auto space-y-4">
        {/* Header */}
        <div className="border-b border-slate-800 pb-3 text-center">
          <h1 className="text-lg font-bold text-white tracking-tight">{resume.contact.name || "Candidate Name"}</h1>
          <div className="text-[11px] text-slate-400 mt-1 flex justify-center flex-wrap gap-2">
            {resume.contact.email && <span>{resume.contact.email}</span>}
            {resume.contact.phone && <span>• {resume.contact.phone}</span>}
            {resume.contact.location && <span>• {resume.contact.location}</span>}
            {resume.contact.linkedin && <span>• {resume.contact.linkedin}</span>}
          </div>
        </div>

        {/* Summary */}
        {resume.summary && (
          <div>
            <h2 className="text-[11px] font-bold text-blue-400 uppercase tracking-wider mb-1">Professional Summary</h2>
            <p className="text-slate-300 leading-relaxed">{resume.summary}</p>
          </div>
        )}

        {/* Skills */}
        {resume.skills && resume.skills.length > 0 && (
          <div>
            <h2 className="text-[11px] font-bold text-blue-400 uppercase tracking-wider mb-1">Skills</h2>
            <p className="text-slate-300">{resume.skills.join(", ")}</p>
          </div>
        )}

        {/* Experience */}
        {resume.experience && resume.experience.length > 0 && (
          <div>
            <h2 className="text-[11px] font-bold text-blue-400 uppercase tracking-wider mb-2">Experience</h2>
            <div className="space-y-3">
              {resume.experience.map((exp, i) => (
                <div key={i}>
                  <div className="flex justify-between font-semibold text-slate-200">
                    <span>{exp.title} — {exp.company}</span>
                    <span className="text-slate-500 font-normal text-[11px]">{exp.start_date} - {exp.end_date || "Present"}</span>
                  </div>
                  <ul className="list-disc list-inside mt-1 space-y-1 text-slate-400">
                    {exp.bullets.map((b, bi) => (
                      <li key={bi} className="leading-relaxed">{b}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Education */}
        {resume.education && resume.education.length > 0 && (
          <div>
            <h2 className="text-[11px] font-bold text-blue-400 uppercase tracking-wider mb-1">Education</h2>
            {resume.education.map((edu, i) => (
              <div key={i} className="flex justify-between text-slate-300">
                <span>{edu.degree}, {edu.school}</span>
                <span className="text-slate-500 text-[11px]">{edu.start_date} - {edu.end_date}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

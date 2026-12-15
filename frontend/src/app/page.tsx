"use client";

import React, { useState, useEffect, useMemo } from "react";
import { Navbar } from "../components/Navbar";
import { ScoreGauge } from "../components/ScoreGauge";
import { StrengthWeaknessCard } from "../components/StrengthWeaknessCard";
import { DiffView } from "../components/DiffView";
import { CoverLetterEditor } from "../components/CoverLetterEditor";
import { DocumentPreview } from "../components/DocumentPreview";
import {
  Resume,
  JobDescription,
  ATSScoreResult,
  StrengthsWeaknessesResult,
  TailorResumeResult,
  CoverLetterResult,
  uploadResumeFile,
  uploadJobDescription,
  fetchATSScore,
  fetchStrengthsWeaknesses,
  fetchTailoredResume,
  fetchCoverLetter,
  applyAcceptedChanges,
  AuthUser,
  authenticate,
  fetchCurrentUser,
  deleteCurrentAccount,
  getStoredToken,
} from "../lib/apiClient";
import {
  UploadCloud,
  FileText,
  Briefcase,
  Sparkles,
  ArrowRight,
  Loader2,
  CheckCircle2,
  ShieldCheck,
  Zap,
  Layers,
} from "lucide-react";

export default function Home() {
  const [activeTab, setActiveTab] = useState<string>("upload");
  const [file, setFile] = useState<File | null>(null);
  const [jdText, setJdText] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStep, setProcessingStep] = useState("");
  const [error, setError] = useState("");

  // Pipeline Data State
  const [resume, setResume] = useState<Resume | null>(null);
  const [jobDescription, setJobDescription] = useState<JobDescription | null>(null);
  const [score, setScore] = useState<ATSScoreResult | null>(null);
  const [critique, setCritique] = useState<StrengthsWeaknessesResult | null>(null);
  const [tailor, setTailor] = useState<TailorResumeResult | null>(null);
  const [decisions, setDecisions] = useState<Record<number, "accepted" | "rejected" | "pending">>({});
  const [coverLetter, setCoverLetter] = useState<CoverLetterResult | null>(null);
  const [coverTone, setCoverTone] = useState<"formal" | "enthusiastic" | "concise">("formal");
  const [coverLength, setCoverLength] = useState<"short" | "standard" | "detailed">("standard");
  const [isCoverRegen, setIsCoverRegen] = useState(false);
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [authSubmitting, setAuthSubmitting] = useState(false);
  const finalResume = useMemo(
    () => resume ? applyAcceptedChanges(resume, tailor?.changes ?? [], decisions) : null,
    [resume, tailor, decisions],
  );

  function clearResumeSession() {
    ["resumeiq_active_resume", "resumeiq_active_jd", "resumeiq_active_score", "resumeiq_active_critique", "resumeiq_active_tailor", "resumeiq_active_cover_letter", "resumeiq_active_decisions"].forEach((key) => window.sessionStorage.removeItem(key));
  }

  // Load from session storage on mount
  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      const timer = window.setTimeout(() => setAuthLoading(false), 0);
      return () => window.clearTimeout(timer);
    }
    fetchCurrentUser()
      .then((user) => {
        setAuthUser(user);
        try {
          const analysisVersion = "score-gap-alignment-v2";
          if (window.sessionStorage.getItem("resumeiq_analysis_version") !== analysisVersion) {
            [
              "resumeiq_active_score",
              "resumeiq_active_critique",
              "resumeiq_active_tailor",
              "resumeiq_active_decisions",
              "resumeiq_active_cover_letter",
            ].forEach((key) => window.sessionStorage.removeItem(key));
            window.sessionStorage.setItem("resumeiq_analysis_version", analysisVersion);
          }
          const savedResume = window.sessionStorage.getItem("resumeiq_active_resume");
          if (savedResume) setResume(JSON.parse(savedResume));
          const savedJd = window.sessionStorage.getItem("resumeiq_active_jd");
          if (savedJd) setJobDescription(JSON.parse(savedJd));
          const savedScore = window.sessionStorage.getItem("resumeiq_active_score");
          if (savedScore) setScore(JSON.parse(savedScore));
          const savedCritique = window.sessionStorage.getItem("resumeiq_active_critique");
          if (savedCritique) setCritique(JSON.parse(savedCritique));
          const savedTailor = window.sessionStorage.getItem("resumeiq_active_tailor");
          if (savedTailor) setTailor(JSON.parse(savedTailor));
          const savedCoverLetter = window.sessionStorage.getItem("resumeiq_active_cover_letter");
          if (savedCoverLetter) setCoverLetter(JSON.parse(savedCoverLetter));
          const savedDecisions = window.sessionStorage.getItem("resumeiq_active_decisions");
          if (savedDecisions) setDecisions(JSON.parse(savedDecisions));
        } catch {}
      })
      .catch(() => {
        window.sessionStorage.removeItem("resumeiq_access_token");
        clearResumeSession();
      })
      .finally(() => setAuthLoading(false));
  }, []);

  const handleAuthSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setAuthError("");
    setAuthSubmitting(true);
    try {
      const result = await authenticate(authEmail, authPassword, authMode);
      window.sessionStorage.setItem("resumeiq_access_token", result.access_token);
      setAuthUser(result.user);
      setAuthPassword("");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setAuthSubmitting(false);
    }
  };

  const handleSignOut = () => {
    window.sessionStorage.removeItem("resumeiq_access_token");
    clearResumeSession();
    setAuthUser(null);
    setResume(null);
    setJobDescription(null);
    setScore(null);
    setCritique(null);
    setTailor(null);
    setCoverLetter(null);
    setDecisions({});
    setFile(null);
    setJdText("");
    setActiveTab("upload");
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm("Delete your ResumeIQ account and queued analysis data? This cannot be undone.")) return;
    try {
      await deleteCurrentAccount();
      handleSignOut();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the account.");
    }
  };

  const handleStartAnalysis = async () => {
    if (!file) {
      setError("Please select a resume file (PDF or DOCX).");
      return;
    }
    setError("");
    setIsProcessing(true);
    setScore(null);
    setCritique(null);
    setTailor(null);
    setCoverLetter(null);
    setDecisions({});
    ["resumeiq_active_score", "resumeiq_active_critique", "resumeiq_active_tailor", "resumeiq_active_cover_letter", "resumeiq_active_decisions"].forEach((key) => window.sessionStorage.removeItem(key));
    try {
      setProcessingStep("Parsing resume & detecting layout red flags...");
      const parsedResume = await uploadResumeFile(file);
      setResume(parsedResume);
      window.sessionStorage.setItem("resumeiq_active_resume", JSON.stringify(parsedResume));

      let parsedJd: JobDescription | null = null;
      if (jdText.trim()) {
        setProcessingStep("Parsing target job description & extracting skills...");
        parsedJd = await uploadJobDescription(jdText.trim());
        setJobDescription(parsedJd);
        window.sessionStorage.setItem("resumeiq_active_jd", JSON.stringify(parsedJd));
      } else {
        setJobDescription(null);
        window.sessionStorage.removeItem("resumeiq_active_jd");
      }

      setProcessingStep("Evaluating ATS sub-scores against RAG knowledge base...");
      const atsScore = await fetchATSScore(parsedResume, parsedJd);
      setScore(atsScore);
      window.sessionStorage.setItem("resumeiq_active_score", JSON.stringify(atsScore));

      setProcessingStep("Generating qualitative strengths & actionable feedback...");
      const critiqueResult = await fetchStrengthsWeaknesses(parsedResume, parsedJd);
      setCritique(critiqueResult);
      window.sessionStorage.setItem("resumeiq_active_critique", JSON.stringify(critiqueResult));

      if (parsedJd) {
        setProcessingStep("Computing skill gaps & tailoring resume bullets...");
        const tailorResult = await fetchTailoredResume(parsedResume, parsedJd);
        setTailor(tailorResult);
        window.sessionStorage.setItem("resumeiq_active_tailor", JSON.stringify(tailorResult));
        const initialDec: Record<number, "accepted" | "rejected" | "pending"> = {};
        tailorResult.changes.forEach((_, idx) => (initialDec[idx] = "pending"));
        setDecisions(initialDec);
        window.sessionStorage.setItem("resumeiq_active_decisions", JSON.stringify(initialDec));

        setProcessingStep("Drafting personalized cover letter with tone matching...");
        const clResult = await fetchCoverLetter(parsedResume, parsedJd, coverTone, coverLength);
        setCoverLetter(clResult);
        window.sessionStorage.setItem("resumeiq_active_cover_letter", JSON.stringify(clResult));
      }

      setActiveTab("score");
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred during analysis.");
    } finally {
      setIsProcessing(false);
      setProcessingStep("");
    }
  };

  const handleCoverLetterRegen = async (
    t: "formal" | "enthusiastic" | "concise",
    l: "short" | "standard" | "detailed"
  ) => {
    if (!resume || !jobDescription) return;
    setIsCoverRegen(true);
    try {
      const res = await fetchCoverLetter(resume, jobDescription, t, l);
      setCoverLetter(res);
      window.sessionStorage.setItem("resumeiq_active_cover_letter", JSON.stringify(res));
    } catch (err) {
      console.error(err);
    } finally {
      setIsCoverRegen(false);
    }
  };

  if (authLoading) {
    return <div className="auth-shell"><div className="auth-card text-center text-slate-300">Checking your account…</div></div>;
  }

  if (!authUser) {
    return (
      <div className="auth-shell">
        <section className="auth-card">
          <div className="auth-brand flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center"><Sparkles className="w-5 h-5 text-white" /></div>
            <strong className="text-xl text-white">ResumeIQ</strong>
          </div>
          <p className="eyebrow text-blue-300">Resume intelligence</p>
          <h1>{authMode === "login" ? "Welcome back" : "Create your account"}</h1>
          <p className="auth-description">Sign in to score, improve, and export your resume.</p>
          <form className="auth-form" onSubmit={handleAuthSubmit}>
            <label>Email<input type="email" autoComplete="email" required value={authEmail} onChange={(event) => setAuthEmail(event.target.value)} /></label>
            <label>Password<input type="password" autoComplete={authMode === "login" ? "current-password" : "new-password"} minLength={12} maxLength={128} required value={authPassword} onChange={(event) => setAuthPassword(event.target.value)} /><small>Use at least 12 characters.</small></label>
            {authError && <p role="alert" className="text-sm text-rose-300">{authError}</p>}
            <button className="primary-button" type="submit" disabled={authSubmitting}>{authSubmitting ? "Please wait…" : authMode === "login" ? "Sign In" : "Create Account"}</button>
          </form>
          <button className="auth-mode-button" onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setAuthError(""); }}>
            {authMode === "login" ? "New to ResumeIQ? Create an account" : "Already registered? Sign in"}
          </button>
          <p className="auth-privacy mt-5">Queued resume data is encrypted at rest and retained for up to 7 days. You can delete your account and queued analyses from the account menu.</p>
        </section>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-blue-600 selection:text-white">
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        hasResume={Boolean(resume)}
        userEmail={authUser.email}
        onSignOut={handleSignOut}
        onDeleteAccount={handleDeleteAccount}
      />

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
        {/* TAB 1: UPLOAD & MATCH */}
        {activeTab === "upload" && (
          <div className="space-y-8 animate-fadeIn">
            <div className="text-center max-w-3xl mx-auto space-y-3">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-950/80 border border-blue-800/60 text-blue-400 text-xs font-semibold uppercase tracking-wider">
                <Sparkles className="w-3.5 h-3.5" /> Next-Gen Resume Intelligence
              </div>
              <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight">
                Unlock Your Resume&apos;s <span className="bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">True IQ</span>
              </h1>
              <p className="text-slate-400 text-sm sm:text-base leading-relaxed">
                RAG-powered ATS scoring, section-level qualitative critique, grounded bullet rewriting, and personalized cover letters — grounded strictly in verified evidence.
              </p>
            </div>

            {/* Ingestion Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-4xl mx-auto">
              {/* Resume Ingestion */}
              <div className="bg-slate-900 border border-slate-800/90 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 text-blue-400 font-semibold text-sm mb-3">
                    <FileText className="w-4 h-4" /> 1. Upload Resume File
                  </div>
                  <label className="border-2 border-dashed border-slate-700 hover:border-blue-500 rounded-xl p-8 flex flex-col items-center justify-center cursor-pointer transition bg-slate-950/40">
                    <UploadCloud className="w-10 h-10 text-slate-400 mb-2" />
                    <span className="text-xs font-semibold text-slate-200">
                      {file ? file.name : "Click or drop your resume here"}
                    </span>
                    <span className="text-[11px] text-slate-500 mt-1">Supports PDF, DOCX, TXT up to 10MB</span>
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

              {/* Job Description Ingestion */}
              <div className="bg-slate-900 border border-slate-800/90 rounded-2xl p-6 shadow-xl flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 text-indigo-400 font-semibold text-sm mb-3">
                    <Briefcase className="w-4 h-4" /> 2. Target Job Description (Optional)
                  </div>
                  <textarea
                    rows={8}
                    value={jdText}
                    onChange={(e) => setJdText(e.target.value)}
                    placeholder="Paste the job description or requirements to enable exact skill matching, role taxonomy gap diffing, and tailored bullet rewrites..."
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3.5 text-xs text-slate-200 leading-relaxed focus:outline-none focus:border-indigo-500 font-sans"
                  />
                </div>
              </div>
            </div>

            {error && (
              <div className="max-w-md mx-auto p-3 bg-rose-950/40 border border-rose-800/60 rounded-xl text-xs text-rose-300 text-center">
                {error}
              </div>
            )}

            {/* Launch Action */}
            <div className="text-center pt-2">
              <button
                onClick={handleStartAnalysis}
                disabled={isProcessing || !file}
                className="px-8 py-3.5 rounded-xl bg-gradient-to-r from-blue-600 via-indigo-600 to-emerald-500 hover:opacity-95 text-white font-bold text-sm shadow-xl shadow-blue-900/30 transition inline-flex items-center gap-2 disabled:opacity-50"
              >
                {isProcessing ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" /> {processingStep || "Processing..."}
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" /> Run Full Intelligence Pipeline <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </div>

            {/* Feature Highlights Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-12 border-t border-slate-800/80 max-w-4xl mx-auto text-xs text-slate-400">
              <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-800">
                <ShieldCheck className="w-5 h-5 text-emerald-400 mb-2" />
                <h4 className="font-bold text-slate-200 mb-1">Strict RAG Grounding</h4>
                <p>Every score deduction, critique point, and rewrite is grounded in verified resume facts.</p>
              </div>
              <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-800">
                <Zap className="w-5 h-5 text-blue-400 mb-2" />
                <h4 className="font-bold text-slate-200 mb-1">ATS Vendor Quirks</h4>
                <p>Curated knowledge base covering Workday, Greenhouse, Taleo, and iCIMS parsing rules.</p>
              </div>
              <div className="bg-slate-900/50 p-4 rounded-xl border border-slate-800">
                <Layers className="w-5 h-5 text-indigo-400 mb-2" />
                <h4 className="font-bold text-slate-200 mb-1">Human-In-The-Loop</h4>
                <p>Inspect side-by-side diffs and accept or reject tailoring changes on a per-bullet basis.</p>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: ATS SCORE */}
        {activeTab === "score" && score && (
          <div className="space-y-6 animate-fadeIn">
            <ScoreGauge score={score} />
            <div className="flex justify-between items-center pt-4">
              <button
                onClick={() => setActiveTab("upload")}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Upload New
              </button>
              <button
                onClick={() => setActiveTab("analysis")}
                className="px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-blue-900/30"
              >
                Next: Strengths & Weaknesses <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* TAB 3: STRENGTHS & WEAKNESSES */}
        {activeTab === "analysis" && (
          <div className="space-y-6 animate-fadeIn">
            {critique ? (
              <StrengthWeaknessCard data={critique} />
            ) : (
              <div className="text-center py-12">
                <Loader2 className="w-8 h-8 animate-spin text-blue-400 mx-auto mb-2" />
                <p className="text-sm text-slate-400">Loading analysis...</p>
              </div>
            )}
            <div className="flex justify-between items-center pt-4">
              <button
                onClick={() => setActiveTab("score")}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Back to Score
              </button>
              <button
                onClick={() => setActiveTab("tailor")}
                className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-indigo-900/30"
              >
                Next: Tailor Resume <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* TAB 4: TAILOR RESUME */}
        {activeTab === "tailor" && (
          <div className="space-y-6 animate-fadeIn">
            {tailor ? (
              <DiffView
                changes={tailor.changes}
                warnings={tailor.warnings}
                decisions={decisions}
                onDecision={(idx, dec) => setDecisions((prev) => {
                  const next = { ...prev, [idx]: dec };
                  window.sessionStorage.setItem("resumeiq_active_decisions", JSON.stringify(next));
                  return next;
                })}
              />
            ) : (
              <div className="text-center py-12 text-slate-400 text-sm">
                Provide a target job description on the upload page to enable tailoring.
              </div>
            )}
            <div className="flex justify-between items-center pt-4">
              <button
                onClick={() => setActiveTab("analysis")}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Back to Analysis
              </button>
              <button
                onClick={() => setActiveTab("cover-letter")}
                className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-indigo-900/30"
              >
                Next: Cover Letter <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* TAB 5: COVER LETTER */}
        {activeTab === "cover-letter" && (
          <div className="space-y-6 animate-fadeIn">
            {coverLetter ? (
              <CoverLetterEditor
                coverLetter={coverLetter}
                tone={coverTone}
                length={coverLength}
                onToneChange={(t) => {
                  setCoverTone(t);
                  handleCoverLetterRegen(t, coverLength);
                }}
                onLengthChange={(l) => {
                  setCoverLength(l);
                  handleCoverLetterRegen(coverTone, l);
                }}
                onRegenerate={() => handleCoverLetterRegen(coverTone, coverLength)}
                onDraftChange={(draft) => {
                  setCoverLetter((previous) => previous ? { ...previous, draft } : previous);
                  const saved = window.sessionStorage.getItem("resumeiq_active_cover_letter");
                  if (saved) window.sessionStorage.setItem("resumeiq_active_cover_letter", JSON.stringify({ ...JSON.parse(saved), draft }));
                }}
                isLoading={isCoverRegen}
              />
            ) : (
              <div className="text-center py-12 text-slate-400 text-sm">
                Provide a target job description on the upload tab to generate a custom cover letter.
              </div>
            )}
            <div className="flex justify-between items-center pt-4">
              <button
                onClick={() => setActiveTab("tailor")}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Back to Tailoring
              </button>
              <button
                onClick={() => setActiveTab("documents")}
                className="px-6 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold flex items-center gap-2 shadow-lg shadow-emerald-900/30"
              >
                Next: Export Documents <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* TAB 6: DOCUMENTS */}
        {activeTab === "documents" && resume && (
          <div className="space-y-6 animate-fadeIn">
            {finalResume && <DocumentPreview resume={finalResume} coverLetter={coverLetter?.draft} />}
            <div className="flex justify-between items-center pt-4">
              <button
                onClick={() => setActiveTab("cover-letter")}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold"
              >
                Back to Cover Letter
              </button>
              <button
                onClick={() => setActiveTab("upload")}
                className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold"
              >
                Analyze Another Resume
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

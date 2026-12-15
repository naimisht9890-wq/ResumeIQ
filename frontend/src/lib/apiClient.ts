export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export interface ContactInfo {
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin?: string | null;
}

export interface ExperienceItem {
  title?: string | null;
  company?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  bullets: string[];
}

export interface EducationItem {
  degree?: string | null;
  school?: string | null;
  start_date?: string | null;
  end_date?: string | null;
}

export interface ProjectItem {
  name?: string | null;
  description?: string | null;
  bullets: string[];
}

export interface Resume {
  contact: ContactInfo;
  summary?: string | null;
  experience: ExperienceItem[];
  education: EducationItem[];
  skills: string[];
  projects: ProjectItem[];
  certifications: string[];
  red_flags: string[];
}

export interface JobDescription {
  title?: string | null;
  company?: string | null;
  raw_text: string;
  required_skills: string[];
  preferred_skills: string[];
  responsibilities: string[];
}

export interface ScoreBreakdown {
  format_compliance: number;
  section_completeness: number;
  keyword_match: number;
  quantification: number;
  readability: number;
}

export interface Citation {
  rule_id: string;
  source: string;
  note: string;
}

export interface ATSScoreResult {
  overall: number;
  breakdown: ScoreBreakdown;
  citations: Citation[];
}

export interface FeedbackItem {
  section: string;
  point: string;
  evidence?: string | null;
  suggestion?: string | null;
}

export interface StrengthsWeaknessesResult {
  strengths: FeedbackItem[];
  weaknesses: FeedbackItem[];
  citations: Citation[];
}

export interface TailoredChange {
  section: string;
  original_text: string;
  suggested_text: string;
  reason: string;
  supported_by_resume: boolean;
}

export function applyAcceptedChanges(
  source: Resume,
  changes: TailoredChange[],
  decisions: Record<number, "accepted" | "rejected" | "pending">,
): Resume {
  const result = JSON.parse(JSON.stringify(source)) as Resume;
  changes.forEach((change, index) => {
    if (decisions[index] !== "accepted" || !change.supported_by_resume) return;
    let applied = false;
    const section = change.section.toLowerCase();
    const replace = (value: string | null | undefined): string | null | undefined => {
      if (!applied && value === change.original_text) {
        applied = true;
        return change.suggested_text;
      }
      return value;
    };
    if (section.includes("summary")) {
      result.summary = replace(result.summary) ?? result.summary;
    } else if (section.includes("project")) {
      for (const project of result.projects) {
        project.name = replace(project.name) ?? project.name;
        project.description = replace(project.description) ?? project.description;
        project.bullets = project.bullets.map((text) => replace(text) as string);
      }
    } else {
      for (const experience of result.experience) {
        experience.bullets = experience.bullets.map((text) => replace(text) as string);
      }
    }
  });
  return result;
}

export interface TailorResumeResult {
  changes: TailoredChange[];
  warnings: string[];
  citations: Citation[];
}

export interface CoverLetterResult {
  draft: string;
  resume_facts_used: string[];
  warnings: string[];
  citations: Citation[];
}

export interface JobStatusResult {
  job_id: string;
  operation: string;
  status: "queued" | "running" | "completed" | "failed";
  error?: string | null;
  result?: unknown | null;
}

export interface AuthUser {
  user_id: string;
  email: string;
}

export interface AuthTokenResult {
  access_token: string;
  expires_in: number;
  user: AuthUser;
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem("resumeiq_access_token");
}

export function getAuthHeaders(): Record<string, string> {
  const token = getStoredToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function authenticate(email: string, password: string, mode: "login" | "register"): Promise<AuthTokenResult> {
  const response = await fetch(`${API_BASE_URL}/v1/auth/${mode}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return readJsonResponse<AuthTokenResult>(response);
}

export async function fetchCurrentUser(): Promise<AuthUser> {
  const response = await fetch(`${API_BASE_URL}/v1/auth/me`, { headers: getAuthHeaders() });
  return readJsonResponse<AuthUser>(response);
}

export async function deleteCurrentAccount(): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/v1/auth/account`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.detail || "Could not delete the account.");
  }
}

export async function uploadResumeFile(file: File): Promise<Resume> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_BASE_URL}/v1/resumes`, {
    method: "POST",
    headers: { ...getAuthHeaders() },
    body: formData,
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: "Upload failed" }));
    throw new Error(err.detail || "Failed to upload and parse resume.");
  }
  return response.json();
}

export async function uploadJobDescription(text: string): Promise<JobDescription> {
  const response = await fetch(`${API_BASE_URL}/v1/job-descriptions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeaders(),
    },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: "Parsing failed" }));
    throw new Error(err.detail || "Failed to parse job description.");
  }
  return response.json();
}

export async function fetchATSScore(resume: Resume, jobDescription?: JobDescription | null): Promise<ATSScoreResult> {
  return runFeatureJob<ATSScoreResult>("/v1/ats-score", {
    resume,
    job_description: jobDescription || null,
  });
}

export async function fetchStrengthsWeaknesses(resume: Resume, jobDescription?: JobDescription | null): Promise<StrengthsWeaknessesResult> {
  return runFeatureJob<StrengthsWeaknessesResult>(
    "/v1/analysis/strengths-weaknesses",
    { resume, job_description: jobDescription || null },
  );
}

export async function fetchTailoredResume(resume: Resume, jobDescription: JobDescription): Promise<TailorResumeResult> {
  return runFeatureJob<TailorResumeResult>("/v1/resumes/tailor", {
    resume,
    job_description: jobDescription,
  });
}

export async function fetchCoverLetter(
  resume: Resume,
  jobDescription: JobDescription,
  tone: "formal" | "enthusiastic" | "concise" = "formal",
  length: "short" | "standard" | "detailed" = "standard"
): Promise<CoverLetterResult> {
  return runFeatureJob<CoverLetterResult>("/v1/cover-letters", {
    resume,
    job_description: jobDescription,
    tone,
    length,
  });
}

async function runFeatureJob<T>(endpoint: string, payload: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify(payload),
  });
  const initial = await readJsonResponse<JobStatusResult>(response);
  const deadline = Date.now() + 5 * 60 * 1000;
  let delay = 1000;

  while (Date.now() < deadline) {
    if (initial.status === "failed") {
      throw new Error(initial.error || "The requested analysis failed.");
    }
    const pollResponse = await fetch(`${API_BASE_URL}/v1/jobs/${initial.job_id}`, {
      headers: { ...getAuthHeaders() },
    });
    const job = await readJsonResponse<JobStatusResult>(pollResponse);
    if (job.status === "failed") {
      throw new Error(job.error || "The requested analysis failed.");
    }
    if (job.status === "completed") {
      if (job.result == null) throw new Error("The completed job returned no result.");
      await fetch(`${API_BASE_URL}/v1/jobs/${initial.job_id}`, {
        method: "DELETE",
        headers: { ...getAuthHeaders() },
      }).catch(() => undefined);
      return job.result as T;
    }
    await new Promise((resolve) => window.setTimeout(resolve, delay));
    delay = Math.min(Math.round(delay * 1.5), 4000);
  }

  throw new Error("The analysis is taking longer than expected. Please try again.");
}

async function readJsonResponse<T>(response: Response): Promise<T> {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "Request failed.";
    throw new Error(detail);
  }
  return data as T;
}

export async function downloadRenderedResume(
  resume: Resume,
  format: "pdf" | "docx" = "pdf",
  style: "ats_safe" | "visual" = "ats_safe",
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/v1/resumes/render`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeaders(),
    },
    body: JSON.stringify({ resume, format, style }),
  });
  if (!response.ok) throw new Error("Failed to render resume.");
  return response.blob();
}

export async function downloadRenderedCoverLetter(draft: string, format: "pdf" | "docx"): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/v1/cover-letters/render`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify({ draft, format }),
  });
  if (!response.ok) throw new Error("Failed to render cover letter.");
  return response.blob();
}

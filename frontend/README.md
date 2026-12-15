# ResumeIQ frontend

The ResumeIQ web workspace is built with Next.js, React, TypeScript, and
Tailwind CSS. It connects to the FastAPI service in the repository root.

## Run locally

1. Install the Python dependencies from the repository root and configure
   `GROQ_API_KEY` in the root `.env` file.
2. Start the API from the repository root:

   ```bash
   uvicorn app.main:app --reload
   ```

   The API starts its SQLite-backed job worker automatically by default.
   To run a separate worker process instead, set `RESUMEIQ_WORKER_MODE=external`
   for the API and run this command in another terminal from the repository root:

   ```bash
   python -m app.worker
   ```

   Keep one worker process running. Use `python -m app.worker --once` to
   process at most one queued job and exit.

3. Install frontend dependencies and start Next.js:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

The frontend uses `http://127.0.0.1:8000` by default. To use another API
address, set `NEXT_PUBLIC_API_BASE_URL` in the frontend environment before
starting or building the app.

Job records and completed results are stored in `data/resumeiq.sqlite3` by
default. Set `RESUMEIQ_DATABASE_PATH` to move the database. Queued request
payloads are removed after a job completes or fails; completed and failed
results are eligible for cleanup after seven days when the worker is running.
The local database is ignored by Git and may contain personal resume data in
job results; restrict access to the database file and its backups.

Curated guidance from `knowledge/resume_best_practices.json` is indexed in the
same SQLite database using FTS5 and ranked with BM25, filtered by rule
category. The index refreshes automatically when the JSON corpus changes.
Generated feedback, tailoring, cover-letter, and ATS responses include
citations for retrieved rules. ATS scores remain deterministic; retrieved ATS
guidance is shown as context and does not change the numeric score.

## Workspace features

- Upload a PDF, DOCX, or TXT resume by browsing or dragging it into the drop
  area, then paste a target job description.
- View the ATS compatibility score, its component scores and scoring notes,
  and the required/preferred skill gaps.
- Generate strengths and improvement feedback, review and accept/reject
  resume-tailoring suggestions, create a cover-letter draft, and download an
  ATS-friendly DOCX or PDF. PDF resumes can also be previewed in the workspace.
- Choose a formal, enthusiastic, or concise cover-letter tone and a target
  length. Edit the generated draft in the browser and download it as text.

## Demo limitations

This project is currently a portfolio/demo application, not a public
multi-user service. It does not have user authentication, per-user data
ownership, or a user-triggered data deletion flow. Do not deploy it for
untrusted users or upload sensitive resumes to a publicly reachable instance.
The SQLite job store retains completed and failed results for up to seven days;
the host must also protect the database file and its backups.

The retrieval layer uses category-filtered SQLite FTS5/BM25 over the curated
resume best-practices corpus. It is not a dense/vector or hybrid embedding
retriever. ATS scores are deterministic and explainable; retrieved citations
provide context but do not alter the score. Resume export currently supports
DOCX and PDF, with an in-workspace PDF preview; cover-letter drafts download
as plain text. PDF/DOCX layout detection uses conservative heuristics and can
produce false positives. Tailoring checks flag unsupported numeric claims and
missing job-target skills for human review; these checks do not prove that all
generated wording is factually correct.

The production case study additionally describes hosted authentication,
user-owned deletion, rate limiting, encrypted managed storage, dense/hybrid
retrieval, a human-annotated evaluation set, and multi-instance worker
scaling. Those items require further implementation and/or deployment-specific
configuration before the project can be considered production-ready.

The automated suite is a regression suite, not the case study's 30-50 item
human-annotated golden evaluation set or LLM-as-judge. Do not treat passing
tests as validated real-world scoring accuracy.

## Checks

```bash
npm run lint
npm run build
```

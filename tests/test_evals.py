import unittest
from app.models.schemas import (
    ATSScoreRequest,
    ContactInfo,
    CoverLetterRequest,
    ExperienceItem,
    JobDescription,
    RenderResumeRequest,
    Resume,
    StrengthsWeaknessesRequest,
    TailorResumeRequest,
)
from app.pipelines.ats_scoring import pipeline as ats_pipeline
from app.pipelines.critique import pipeline as critique_pipeline
from app.pipelines.tailoring import pipeline as tailoring_pipeline
from app.pipelines.cover_letter import pipeline as cover_letter_pipeline
from app.pipelines.rendering import pipeline as rendering_pipeline
from evals.factuality_checker import verify_text_factuality
from evals.llm_judge import run_golden_set_evaluation


class EvalsAndPipelinesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.resume = Resume(
            contact=ContactInfo(name="Jane Doe", email="jane@example.com"),
            summary="Full stack engineer with 5 years experience.",
            experience=[
                ExperienceItem(
                    title="Software Engineer",
                    company="TechCorp",
                    bullets=["Increased database query speed by 40% using Redis."],
                )
            ],
            skills=["Python", "FastAPI", "Redis", "PostgreSQL"],
        )
        self.jd = JobDescription(
            title="Senior Python Engineer",
            company="Innovate AI",
            raw_text="Looking for senior Python engineer with Redis and FastAPI.",
            required_skills=["Python", "FastAPI", "Redis"],
        )

    def test_factuality_checker_accepts_valid_resume_facts(self) -> None:
        generated_text = "Experienced with Python, FastAPI, and Redis; increased speed by 40%."
        result = verify_text_factuality(generated_text, self.resume)
        self.assertTrue(result.is_factual)
        self.assertEqual(len(result.violations), 0)

    def test_factuality_checker_catches_hallucinated_metrics(self) -> None:
        hallucinated_text = "Managed a $5,000,000 budget and scaled users by 99%."
        result = verify_text_factuality(hallucinated_text, self.resume)
        self.assertFalse(result.is_factual)
        self.assertTrue(len(result.violations) > 0)

    def test_ats_scoring_pipeline_executes_successfully(self) -> None:
        result = ats_pipeline.run(ATSScoreRequest(resume=self.resume, job_description=self.jd))
        self.assertGreater(result.overall, 0)
        self.assertIsNotNone(result.breakdown)
        self.assertGreater(len(result.citations), 0)

    def test_critique_pipeline_executes_successfully(self) -> None:
        result = critique_pipeline.run(StrengthsWeaknessesRequest(resume=self.resume, job_description=self.jd))
        self.assertIsInstance(result.strengths, list)
        self.assertIsInstance(result.weaknesses, list)
        self.assertGreater(len(result.citations), 0)

    def test_tailoring_pipeline_executes_successfully(self) -> None:
        result = tailoring_pipeline.run(TailorResumeRequest(resume=self.resume, job_description=self.jd))
        self.assertIsInstance(result.changes, list)

    def test_cover_letter_pipeline_executes_successfully(self) -> None:
        result = cover_letter_pipeline.run(CoverLetterRequest(resume=self.resume, job_description=self.jd, tone="formal"))
        self.assertIn("Jane Doe", result.draft)

    def test_rendering_pipeline_renders_valid_docx_and_pdf(self) -> None:
        docx_bytes, docx_name, _ = rendering_pipeline.run(RenderResumeRequest(resume=self.resume, format="docx"))
        self.assertTrue(len(docx_bytes) > 0)
        self.assertTrue(docx_name.endswith(".docx"))

        pdf_bytes, pdf_name, _ = rendering_pipeline.run(RenderResumeRequest(resume=self.resume, format="pdf"))
        self.assertTrue(len(pdf_bytes) > 0)
        self.assertTrue(pdf_name.endswith(".pdf"))

    def test_golden_set_eval_runs(self) -> None:
        report = run_golden_set_evaluation()
        self.assertGreater(report["total_samples"], 0)
        self.assertGreaterEqual(report["accuracy_pct"], 50)


if __name__ == "__main__":
    unittest.main()

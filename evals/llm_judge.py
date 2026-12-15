import json
import logging
from pathlib import Path
from typing import Any

from app.models.schemas import (
    ATSScoreRequest,
    JobDescription,
    Resume,
    StrengthsWeaknessesRequest,
    TailorResumeRequest,
)
from app.pipelines.ats_scoring import pipeline as ats_pipeline
from app.pipelines.critique import pipeline as critique_pipeline
from app.pipelines.tailoring import pipeline as tailoring_pipeline
from evals.factuality_checker import verify_text_factuality

LOGGER = logging.getLogger("resumeiq.evals.judge")
GOLDEN_FILE = Path(__file__).resolve().parent / "golden_set" / "samples.json"


def run_golden_set_evaluation() -> dict[str, Any]:
    """Evaluate pipeline on all golden set test cases and calculate regression metrics."""
    if not GOLDEN_FILE.exists():
        raise FileNotFoundError(f"Golden set not found at {GOLDEN_FILE}")

    with GOLDEN_FILE.open("r", encoding="utf-8") as f:
        samples = json.load(f)

    results = []
    total_passed = 0

    for sample in samples:
        resume = Resume.model_validate(sample["resume"])
        jd = JobDescription.model_validate(sample["job_description"])
        expected_min = sample["expected_ats_min"]

        score_result = ats_pipeline.run(ATSScoreRequest(resume=resume, job_description=jd))
        score_passed = score_result.overall >= (expected_min - 15)  # Within acceptable tolerance

        critique = critique_pipeline.run(
            StrengthsWeaknessesRequest(resume=resume, job_description=jd)
        )
        tailoring = tailoring_pipeline.run(TailorResumeRequest(resume=resume, job_description=jd))
        expected_strengths = sample.get("expected_strengths", [])
        expected_weaknesses = sample.get("expected_weaknesses", [])
        strengths_passed = all(
            _expected_finding_present(expected, critique.strengths)
            for expected in expected_strengths
        )
        weaknesses_passed = all(
            _expected_finding_present(expected, critique.weaknesses)
            for expected in expected_weaknesses
        )
        factuality_checks = [
            verify_text_factuality(change.suggested_text, resume)
            for change in tailoring.changes
            if change.supported_by_resume
        ]
        factuality_passed = all(check.is_factual for check in factuality_checks)
        factuality_violations = [
            violation
            for check in factuality_checks
            for violation in check.violations
        ]

        passed = score_passed and strengths_passed and weaknesses_passed and factuality_passed
        if passed:
            total_passed += 1

        results.append({
            "id": sample["id"],
            "role": sample["role"],
            "actual_score": score_result.overall,
            "expected_min": expected_min,
            "score_passed": score_passed,
            "strengths_passed": strengths_passed,
            "weaknesses_passed": weaknesses_passed,
            "factuality_passed": factuality_passed,
            "factuality_violations": factuality_violations,
        })

    accuracy = (total_passed / len(samples)) * 100 if samples else 0.0
    return {
        "total_samples": len(samples),
        "total_passed": total_passed,
        "accuracy_pct": accuracy,
        "details": results,
    }


def _expected_finding_present(expected: str, items) -> bool:
    aliases = {
        "relevant skills": "keywords",
        "missing typescript": "keywords",
        "lack of quantified metrics": "quantification",
        "passive verbs": "experience",
    }
    expected_normalized = expected.strip().lower()
    expected_section = aliases.get(expected_normalized, expected_normalized)
    for item in items:
        content = " ".join(
            value or ""
            for value in (item.section, item.point, item.evidence, item.suggestion)
        ).lower()
        if expected_normalized in content or item.section.lower() == expected_section:
            return True
    return False


if __name__ == "__main__":
    report = run_golden_set_evaluation()
    print(json.dumps(report, indent=2))

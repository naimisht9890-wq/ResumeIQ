import unittest

from app.models.schemas import (
    ContactInfo,
    CoverLetterRequest,
    CoverLetterResult,
    JobDescription,
    Resume,
    SkillGapAnalysisResult,
)
from app.services.cover_letter_generator import (
    _build_user_prompt,
    _add_length_warning,
    _validate_fact_references,
    _validate_result,
)


class CoverLetterGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.request = CoverLetterRequest(
            resume=Resume(
                contact=ContactInfo(name="Jane Doe"),
                summary="Backend engineer experienced in APIs.",
                skills=["Python"],
            ),
            job_description=JobDescription(
                raw_text="Python backend developer",
                required_skills=["Python"],
            ),
        )

    def test_valid_draft_and_fact_reference_are_accepted(self) -> None:
        result = _validate_result(
            {
                "draft": (
                    "I am interested in the Python backend developer role. "
                    "My background includes building reliable APIs."
                ),
                "resume_facts_used": [
                    "Backend engineer experienced in APIs.",
                    "Python",
                ],
                "warnings": [],
            }
        )

        _validate_fact_references(result, self.request)

    def test_unknown_fact_reference_is_rejected(self) -> None:
        result = _validate_result(
            {
                "draft": "I managed a large cloud platform.",
                "resume_facts_used": [
                    "Managed a large cloud platform.",
                ],
                "warnings": [],
            }
        )

        with self.assertRaises(ValueError):
            _validate_fact_references(result, self.request)

    def test_empty_draft_is_rejected(self) -> None:
        result = _validate_result(
            {
                "draft": " ",
                "resume_facts_used": [],
                "warnings": ["The resume does not provide enough evidence."],
            }
        )

        with self.assertRaises(ValueError):
            _validate_fact_references(result, self.request)

    def test_cover_letter_controls_default_to_formal_standard(self) -> None:
        self.assertEqual(self.request.tone, "formal")
        self.assertEqual(self.request.length, "standard")

    def test_cover_letter_controls_reject_unsupported_options(self) -> None:
        with self.assertRaises(ValueError):
            CoverLetterRequest(
                resume=self.request.resume,
                job_description=self.request.job_description,
                tone="casual",
            )

    def test_generation_prompt_includes_requested_tone_and_length(self) -> None:
        request = CoverLetterRequest(
            resume=self.request.resume,
            job_description=self.request.job_description,
            tone="enthusiastic",
            length="short",
        )
        prompt = _build_user_prompt(
            request,
            skill_gap=SkillGapAnalysisResult(
                required_match_rate=1,
                total_target_skills=1,
                matched_target_skills=1,
            ),
            rules=[],
        )

        self.assertIn("Requested tone: enthusiastic", prompt)
        self.assertIn("Requested length: short (100-150 words)", prompt)

    def test_out_of_range_cover_letter_length_adds_review_warning(self) -> None:
        result = CoverLetterResult(
            draft="This draft is much shorter than the requested standard length.",
        )

        _add_length_warning(result, self.request)

        self.assertTrue(
            any("selected standard length targets 180-250 words" in warning
                for warning in result.warnings)
        )


if __name__ == "__main__":
    unittest.main()

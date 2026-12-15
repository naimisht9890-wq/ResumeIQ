import logging
from typing import Any
from fastapi import APIRouter, Depends, HTTPException

from app.models.schemas import (
    FeedbackItem,
    StrengthsWeaknessesRequest,
    StrengthsWeaknessesResult,
)
from app.rag.retriever import citations_from_chunks, hybrid_retrieve
from app.llm.client import get_llm_client, get_prompt_template
from app.services.auth import AuthenticatedUser, get_current_user
from app.services.feedback_analyzer import analyze_strengths_weaknesses
from app.services.ats_scoring import _score_keywords, _score_quantification
from evals.factuality_checker import verify_text_factuality

LOGGER = logging.getLogger("resumeiq.pipeline.critique")
router = APIRouter()


class CritiquePipeline:
    """Pipeline for strengths and weaknesses critique grounded in best-practice guidelines."""

    def validate(self, request: StrengthsWeaknessesRequest) -> None:
        if not request.resume:
            raise ValueError("Resume data is required for analysis.")

    def retrieve_context(self, request: StrengthsWeaknessesRequest) -> list[dict[str, Any]]:
        query = f"resume best practices {request.resume.summary or ''} {' '.join(request.resume.skills)}"
        if request.job_description:
            query += f" {request.job_description.raw_text}"
        return hybrid_retrieve(query, corpora=["best_practices", "ats_rules"], top_k=6)

    def build_prompt(
        self,
        request: StrengthsWeaknessesRequest,
        deterministic_findings: StrengthsWeaknessesResult,
        context: list[dict[str, Any]],
    ) -> tuple[str, str]:
        system_prompt = get_prompt_template("critique")
        context_str = "\n".join([f"- [{c.get('rule_id')}]: {c.get('text')}" for c in context])

        findings_str = "DETERMINISTIC FINDINGS:\n"
        for s in deterministic_findings.strengths:
            findings_str += f"Strength ({s.section}): {s.point} | Evidence: {s.evidence}\n"
        for w in deterministic_findings.weaknesses:
            findings_str += f"Weakness ({w.section}): {w.point} | Suggestion: {w.suggestion}\n"

        user_prompt = f"""KNOWLEDGE BASE RULES:
{context_str}

{findings_str}

RESUME SUMMARY:
{request.resume.summary or 'None'}

SKILLS:
{', '.join(request.resume.skills)}

Please synthesize the above into final structured strengths and weaknesses."""

        return system_prompt, user_prompt

    def run(self, request: StrengthsWeaknessesRequest) -> StrengthsWeaknessesResult:
        self.validate(request)
        context = self.retrieve_context(request)
        citations = citations_from_chunks(context, note_prefix="Critique Guideline: ")

        # 1. Deterministic baseline
        deterministic = analyze_strengths_weaknesses(request)
        score_citations = []
        keyword_score = _score_keywords(
            request.resume,
            request.job_description,
            score_citations,
        )
        quantification_score = _score_quantification(
            request.resume,
            score_citations,
        )
        _add_low_score_weaknesses(
            deterministic,
            request,
            keyword_score,
            quantification_score,
            score_citations,
        )
        citations.extend(score_citations)

        # 2. LLM refinement when available
        llm = get_llm_client()
        if llm.is_configured:
            try:
                sys_prompt, user_prompt = self.build_prompt(request, deterministic, context)
                data = llm.generate_json(sys_prompt, user_prompt)
                strengths = _apply_refined_suggestions(
                    deterministic.strengths,
                    data.get("strengths", []),
                    request,
                )
                weaknesses = _apply_refined_suggestions(
                    deterministic.weaknesses,
                    data.get("weaknesses", []),
                    request,
                )
                return StrengthsWeaknessesResult(
                    strengths=strengths,
                    weaknesses=weaknesses,
                    citations=citations,
                )
            except Exception as e:
                LOGGER.warning(f"LLM critique refinement failed, using deterministic: {e}")

        return StrengthsWeaknessesResult(
            strengths=deterministic.strengths,
            weaknesses=deterministic.weaknesses,
            citations=citations,
        )


pipeline = CritiquePipeline()


def _add_low_score_weaknesses(
    result: StrengthsWeaknessesResult,
    request: StrengthsWeaknessesRequest,
    keyword_score: float,
    quantification_score: float,
    score_citations: list[Any],
) -> None:
    if request.job_description and keyword_score < 50:
        skill_evidence = next(
            (
                citation.note
                for citation in score_citations
                if citation.rule_id == "MISSING_TARGET_SKILLS"
            ),
            "The target skill match scored below 50/100.",
        )
        keyword_weakness = FeedbackItem(
            section="keywords",
            point=(
                f"Target skill coverage is low ({keyword_score:.0f}/100). "
                "Several job description skills are not evidenced in the resume."
            ),
            evidence=skill_evidence,
            suggestion=(
                "Add a missing skill only if your experience supports it. "
                "Otherwise, leave it out and emphasize the closest verified work."
            ),
        )
        _replace_or_append_weakness(result, keyword_weakness)

    if quantification_score < 50:
        evidence = next(
            (
                citation.note
                for citation in score_citations
                if citation.rule_id == "MEANINGFUL_QUANTIFICATION"
            ),
            f"Bullet quantification scored {quantification_score:.0f}/100.",
        )
        quantification_weakness = FeedbackItem(
            section="quantification",
            point=(
                f"Bullet quantification is low ({quantification_score:.0f}/100), "
                "even if a few bullets already contain numbers."
            ),
            evidence=evidence,
            suggestion=(
                "Where you can verify the result, add its real scale or impact "
                "such as time saved, users served, volume handled, or quality improved. "
                "Do not estimate or invent metrics."
            ),
        )
        _replace_or_append_weakness(result, quantification_weakness)


def _replace_or_append_weakness(
    result: StrengthsWeaknessesResult,
    weakness: FeedbackItem,
) -> None:
    for index, existing in enumerate(result.weaknesses):
        if existing.section == weakness.section:
            result.weaknesses[index] = weakness
            return
    result.weaknesses.append(weakness)


def _apply_refined_suggestions(
    baseline: list[FeedbackItem],
    generated: list[dict[str, Any]],
    request: StrengthsWeaknessesRequest,
) -> list[FeedbackItem]:
    if len(generated) != len(baseline):
        raise ValueError("LLM critique changed the number of findings.")
    refined: list[FeedbackItem] = []
    for original, item in zip(baseline, generated):
        if item.get("section") != original.section:
            raise ValueError("LLM critique changed a finding section.")
        suggestion = item.get("suggestion")
        if suggestion is not None:
            check = verify_text_factuality(str(suggestion), request.resume)
            if not check.is_factual:
                suggestion = original.suggestion
        refined.append(
            FeedbackItem(
                section=original.section,
                point=original.point,
                evidence=original.evidence,
                suggestion=str(suggestion) if suggestion is not None else original.suggestion,
            )
        )
    return refined


@router.post("/strengths-weaknesses", response_model=StrengthsWeaknessesResult)
def critique_endpoint(
    request: StrengthsWeaknessesRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> StrengthsWeaknessesResult:
    try:
        return pipeline.run(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

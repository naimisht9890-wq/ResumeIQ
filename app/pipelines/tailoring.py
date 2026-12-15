import logging
from typing import Any
from fastapi import APIRouter, Depends, HTTPException

from app.models.schemas import (
    TailorResumeRequest,
    TailorResumeResult,
    TailoredChange,
)
from app.rag.retriever import citations_from_chunks, hybrid_retrieve
from app.llm.client import get_llm_client, get_prompt_template
from app.services.auth import AuthenticatedUser, get_current_user
from app.services.skill_gap_analysis import analyze_skill_gap
from app.services.resume_tailoring import _validate_change_safety
from app.services.ats_scoring import _score_quantification

LOGGER = logging.getLogger("resumeiq.pipeline.tailoring")
router = APIRouter()


class TailoringPipeline:
    """Pipeline for tailoring resume bullets to match JD requirements without hallucinating."""

    def validate(self, request: TailorResumeRequest) -> None:
        if not request.resume:
            raise ValueError("Resume data is required for tailoring.")
        if not request.job_description:
            raise ValueError("Job description is required for tailoring.")

    def retrieve_context(self, request: TailorResumeRequest) -> list[dict[str, Any]]:
        query = f"role taxonomy skills {' '.join(request.job_description.required_skills)} {request.job_description.title or ''}"
        return hybrid_retrieve(query, corpora=["role_taxonomy", "best_practices"], top_k=5)

    def build_prompt(
        self,
        request: TailorResumeRequest,
        skill_gap: Any,
        context: list[dict[str, Any]],
    ) -> tuple[str, str]:
        system_prompt = get_prompt_template("tailor")
        context_str = "\n".join([f"- [{c.get('rule_id')}]: {c.get('text') or c.get('role')}" for c in context])

        bullets_str = f"SUMMARY: {request.resume.summary or ''}\n"
        for exp in request.resume.experience:
            for b in exp.bullets:
                bullets_str += f"- [Experience at {exp.company}]: {b}\n"
        for project in request.resume.projects:
            for b in project.bullets:
                bullets_str += f"- [Project {project.name or ''}]: {b}\n"

        user_prompt = f"""KNOWLEDGE BASE CONTEXT:
{context_str}

TARGET JOB DESCRIPTION:
Title: {request.job_description.title or 'Unknown'}
Required Skills: {', '.join(request.job_description.required_skills)}
Preferred Skills: {', '.join(request.job_description.preferred_skills)}
Raw text summary: {request.job_description.raw_text[:400]}

MATCHED SKILLS: {', '.join(skill_gap.matched_required_skills)}
MISSING SKILLS: {', '.join(skill_gap.missing_required_skills)}

ORIGINAL BULLETS:
{bullets_str}

Rewrite relevant bullets to highlight candidate's true skills using the JD's phrasing. Use an exact original bullet as original_text. When the resume contains relevant evidence, return a useful rewrite even if other job skills are missing. Never add an unsupported skill, tool, employer, achievement, or metric. Do not invent numbers to improve quantification. If no bullet can be safely improved, return an empty changes array and explain the concrete skill or evidence gaps in warnings."""

        return system_prompt, user_prompt

    def run(self, request: TailorResumeRequest) -> TailorResumeResult:
        self.validate(request)
        context = self.retrieve_context(request)
        citations = citations_from_chunks(context, note_prefix="Taxonomy / Tailoring Rule: ")
        skill_gap = analyze_skill_gap(request)

        llm = get_llm_client()
        generation_issue = None
        if llm.is_configured:
            try:
                sys_prompt, user_prompt = self.build_prompt(request, skill_gap, context)
                data = llm.generate_json(sys_prompt, user_prompt)
                changes = [
                    TailoredChange(
                        section=item.get("section", "Experience"),
                        original_text=item.get("original_text", ""),
                        suggested_text=item.get("suggested_text", ""),
                        reason=item.get("reason", ""),
                        supported_by_resume=bool(item.get("supported_by_resume", True)),
                    )
                    for item in data.get("changes", [])
                ]
                result = TailorResumeResult(
                    changes=changes,
                    warnings=data.get("warnings", []),
                    citations=citations,
                )
            except Exception as e:
                LOGGER.warning(f"Tailoring LLM call failed: {e}")
                generation_issue = "The rewrite service could not produce suggestions."
            else:
                _validate_change_safety(result, request)
                if not result.changes:
                    result.warnings.extend(
                        _empty_change_guidance(request, skill_gap)
                    )
                return result

        # Explain the limits when generation is unavailable instead of
        # implying that the resume already matches the job.
        if generation_issue is None:
            generation_issue = "The rewrite service is not configured."
        return TailorResumeResult(
            changes=[],
            warnings=[generation_issue, *_empty_change_guidance(request, skill_gap)],
            citations=citations,
        )


pipeline = TailoringPipeline()


def _empty_change_guidance(
    request: TailorResumeRequest,
    skill_gap: Any,
) -> list[str]:
    guidance: list[str] = []
    missing_skills = (
        skill_gap.missing_required_skills
        + skill_gap.missing_preferred_skills
    )
    if missing_skills:
        missing = ", ".join(missing_skills[:8])
        guidance.append(
            "Unmatched job skills are not added as resume claims because "
            f"the supplied resume does not support them: {missing}. Add them "
            "only if you can substantiate them with real experience."
        )

    citations = []
    quantification_score = _score_quantification(request.resume, citations)
    if quantification_score < 50:
        guidance.append(
            "The resume has limited measurable impact. Add real, verifiable "
            "outcomes to relevant bullets; no numbers were invented."
        )

    if not guidance:
        guidance.append(
            "No safe wording rewrite was identified. This does not mean every "
            "job requirement is present; review the ATS skill-match score and "
            "add only experience you can verify."
        )
    return guidance


@router.post("", response_model=TailorResumeResult)
def tailor_resume_endpoint(
    request: TailorResumeRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> TailorResumeResult:
    try:
        return pipeline.run(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

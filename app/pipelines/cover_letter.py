import logging
from typing import Any
from fastapi import APIRouter, Depends, HTTPException

from app.models.schemas import (
    CoverLetterRequest,
    CoverLetterResult,
)
from app.rag.retriever import citations_from_chunks, hybrid_retrieve
from app.llm.client import get_llm_client, get_prompt_template
from app.services.auth import AuthenticatedUser, get_current_user
from app.services.skill_gap_analysis import analyze_skill_gap
from app.services.cover_letter_generator import _validate_fact_references
from evals.factuality_checker import verify_text_factuality

LOGGER = logging.getLogger("resumeiq.pipeline.cover_letter")
router = APIRouter()


class CoverLetterPipeline:
    """Pipeline for generating customized cover letters tailored to tone and length."""

    def validate(self, request: CoverLetterRequest) -> None:
        if not request.resume:
            raise ValueError("Resume is required for cover letter generation.")
        if not request.job_description:
            raise ValueError("Job description is required for cover letter generation.")

    def retrieve_context(self, request: CoverLetterRequest) -> list[dict[str, Any]]:
        query = f"cover letter tone {request.tone} style template"
        return hybrid_retrieve(query, corpora=["cover_letter_styles", "best_practices"], top_k=4)

    def build_prompt(
        self,
        request: CoverLetterRequest,
        skill_gap: Any,
        context: list[dict[str, Any]],
    ) -> tuple[str, str]:
        system_prompt = get_prompt_template("cover_letter")
        exemplar_str = ""
        for c in context:
            if "exemplar" in c:
                exemplar_str += f"\n--- STYLE EXEMPLAR ({c.get('tone')}) ---\n{c['exemplar']}\n"

        user_prompt = f"""COVER LETTER STYLE EXEMPLARS:
{exemplar_str}

CANDIDATE PROFILE:
Name: {request.resume.contact.name or 'Candidate'}
Summary: {request.resume.summary or ''}
Skills: {', '.join(request.resume.skills)}
Experience Highlights:
"""
        for exp in request.resume.experience:
            user_prompt += f"\n- {exp.title} at {exp.company}: {'; '.join(exp.bullets[:2])}"

        user_prompt += f"""

TARGET JOB:
Role: {request.job_description.title or 'Target Position'}
Company: {request.job_description.company or 'Target Company'}
Required Skills: {', '.join(request.job_description.required_skills)}

PARAMETERS:
Tone: {request.tone}
Length: {request.length}

Generate the complete JSON response with the drafted cover letter and the exact resume facts referenced."""
        return system_prompt, user_prompt

    def run(self, request: CoverLetterRequest) -> CoverLetterResult:
        self.validate(request)
        context = self.retrieve_context(request)
        citations = citations_from_chunks(context, note_prefix="Style Guide: ")
        skill_gap = analyze_skill_gap(request)

        llm = get_llm_client()
        if llm.is_configured:
            try:
                sys_prompt, user_prompt = self.build_prompt(request, skill_gap, context)
                data = llm.generate_json(sys_prompt, user_prompt)
                result = CoverLetterResult(
                    draft=data.get("draft", ""),
                    resume_facts_used=data.get("resume_facts_used", request.resume.skills[:3]),
                    warnings=data.get("warnings", []),
                    citations=citations,
                )
            except Exception as e:
                LOGGER.warning(f"Cover letter LLM call failed: {e}")
            else:
                if not result.draft.strip():
                    raise ValueError("The generated cover letter was empty.")
                unverified_references = _validate_fact_references(
                    result,
                    request,
                    strict=False,
                )
                if unverified_references:
                    result.warnings.append(
                        "Review the draft: some resume facts reported by the "
                        "generator could not be matched to the supplied resume."
                    )
                factuality = verify_text_factuality(result.draft, request.resume)
                if not factuality.is_factual:
                    result.warnings.append(
                        "Review this draft: " + "; ".join(factuality.violations)
                    )
                return result

        # Fallback draft uses only source text and avoids unsupported claims.
        candidate_name = request.resume.contact.name or "Candidate"
        company_name = request.job_description.company or "the hiring team"
        role_title = request.job_description.title or "Target Position"
        evidence = request.resume.summary or next(
            (bullet for item in request.resume.experience for bullet in item.bullets),
            next((project.description for project in request.resume.projects if project.description), ""),
        )
        if not evidence:
            evidence = ", ".join(request.resume.skills[:3])
        fact = request.resume.summary or next(
            (bullet for item in request.resume.experience for bullet in item.bullets),
            next((project.description for project in request.resume.projects if project.description), ""),
        )
        facts = [fact] if fact else request.resume.skills[:3]
        draft = (
            f"Dear {company_name},\n\n"
            f"I am applying for the {role_title} position."
            + (f" My resume describes {evidence}" if evidence else "")
            + f"\n\nThank you for considering my application.\n\nSincerely,\n{candidate_name}"
        )
        return CoverLetterResult(
            draft=draft,
            resume_facts_used=facts,
            warnings=["A concise grounded draft was used because generation was unavailable."],
            citations=citations,
        )


pipeline = CoverLetterPipeline()


@router.post("", response_model=CoverLetterResult)
def cover_letter_endpoint(
    request: CoverLetterRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> CoverLetterResult:
    try:
        return pipeline.run(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

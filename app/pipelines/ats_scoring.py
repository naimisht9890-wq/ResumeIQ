import json
import logging
from typing import Any
from fastapi import APIRouter, Depends, HTTPException

from app.models.schemas import (
    ATSScoreRequest,
    ATSScoreResult,
    Citation,
    ScoreBreakdown,
)
from app.rag.retriever import citations_from_chunks, hybrid_retrieve
from app.llm.client import get_llm_client, get_prompt_template
from app.services.ats_scoring import (
    _score_format,
    _score_keywords,
    _score_quantification,
    _score_readability,
    _score_sections,
)
from app.services.auth import AuthenticatedUser, get_current_user

LOGGER = logging.getLogger("resumeiq.pipeline.ats_scoring")
router = APIRouter()


class ATSScoringPipeline:
    """Pipeline for ATS scoring combining deterministic rules with RAG & LLM grading."""

    def validate(self, request: ATSScoreRequest) -> None:
        if not request.resume:
            raise ValueError("Resume data is required for ATS scoring.")

    def retrieve_context(self, request: ATSScoreRequest) -> list[dict[str, Any]]:
        query = f"ATS parsing formatting rules {request.resume.summary or ''} {' '.join(request.resume.skills)}"
        if request.job_description:
            query += f" {request.job_description.raw_text}"
        return hybrid_retrieve(query, corpora=["ats_rules", "best_practices"], top_k=6)

    def build_prompt(self, request: ATSScoreRequest, context: list[dict[str, Any]]) -> tuple[str, str]:
        system_prompt = get_prompt_template("ats_score")
        context_str = "\n".join([f"- [{c.get('rule_id')}]: {c.get('text')}" for c in context])
        resume = request.resume
        resume_data = {
            "summary": resume.summary,
            "skills": resume.skills,
            "experience": [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in resume.experience],
            "projects": [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in resume.projects],
        }
        job_data = request.job_description.model_dump() if request.job_description and hasattr(request.job_description, "model_dump") else request.job_description.dict() if request.job_description else None
        user_prompt = f"""EVALUATION GUIDELINES FROM KNOWLEDGE BASE:
{context_str}

CANDIDATE RESUME:
{json.dumps(resume_data, ensure_ascii=False)}

TARGET JOB DESCRIPTION:
{json.dumps(job_data, ensure_ascii=False)}

Grade readability only. Quantification is calculated by deterministic resume-bullet checks. Return a readability score from 0 to 100 and a short evidence-based explanation."""
        return system_prompt, user_prompt

    def run(self, request: ATSScoreRequest) -> ATSScoreResult:
        self.validate(request)
        citations: list[Citation] = []
        resume = request.resume

        # 1. Deterministic format and sections
        format_score = _score_format(resume, citations)
        section_score = _score_sections(resume, request.job_description, citations)
        keyword_score = _score_keywords(resume, request.job_description, citations)

        # 2. RAG Context
        retrieved_rules = self.retrieve_context(request)
        citations.extend(citations_from_chunks(retrieved_rules, note_prefix="RAG ATS Rule: "))

        # Keep quantification deterministic so critique and tailoring use the
        # same measurable-bullet rule. Readability can use the LLM evaluator.
        llm = get_llm_client()
        quant_score = _score_quantification(resume, citations)
        read_score = _score_readability(resume, citations)

        if llm.is_configured:
            try:
                sys_prompt, user_prompt = self.build_prompt(request, retrieved_rules)
                llm_output = llm.generate_json(sys_prompt, user_prompt)
                if "readability_score" in llm_output:
                    read_score = _bounded_score(llm_output["readability_score"])
                    citations.append(
                        Citation(
                            rule_id="LLM_READABILITY_EVAL",
                            source="llm_evaluator",
                            note=str(llm_output.get("readability_feedback", "LLM-graded readability")),
                        )
                    )
            except Exception as e:
                LOGGER.warning(f"LLM grading fallback to deterministic: {e}")

        breakdown = ScoreBreakdown(
            format_compliance=round(format_score, 2),
            section_completeness=round(section_score, 2),
            keyword_match=round(keyword_score, 2),
            quantification=round(quant_score, 2),
            readability=round(read_score, 2),
        )

        overall = round(
            breakdown.format_compliance * 0.25
            + breakdown.section_completeness * 0.15
            + breakdown.keyword_match * 0.30
            + breakdown.quantification * 0.20
            + breakdown.readability * 0.10,
            2,
        )

        return ATSScoreResult(
            overall=overall,
            breakdown=breakdown,
            citations=citations,
        )


pipeline = ATSScoringPipeline()


def _bounded_score(value: Any) -> float:
    score = float(value)
    if not 0 <= score <= 100:
        raise ValueError("LLM scoring output must be between 0 and 100.")
    return score


@router.post("", response_model=ATSScoreResult)
def score_resume_endpoint(
    request: ATSScoreRequest,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> ATSScoreResult:
    try:
        return pipeline.run(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

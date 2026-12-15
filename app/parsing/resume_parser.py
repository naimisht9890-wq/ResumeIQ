import json
import logging
import os
from pydantic import ValidationError

from app.llm.client import get_llm_client
from app.models.schemas import Resume

LOGGER = logging.getLogger("resumeiq.parsing.resume")


def parse_resume_text(text: str) -> Resume:
    """Parse raw resume text into a structured Resume schema using the LLM client."""
    if not text.strip():
        raise ValueError("Resume text cannot be empty.")

    system_prompt = """You are a resume information extraction system.
Extract structured information into valid JSON according to the schema:
{
  "contact": { "name": "...", "email": "...", "phone": "...", "location": "...", "linkedin": "..." },
  "summary": "...",
  "experience": [ { "title": "...", "company": "...", "start_date": "...", "end_date": "...", "bullets": ["..."] } ],
  "education": [ { "degree": "...", "school": "...", "start_date": "...", "end_date": "..." } ],
  "skills": ["..."],
  "projects": [ { "name": "...", "description": "...", "bullets": ["..."] } ],
  "certifications": ["..."],
  "red_flags": []
}"""

    user_prompt = f"Parse the following resume text:\n\n{text}"
    client = get_llm_client()
    data = client.generate_json(system_prompt, user_prompt)
    try:
        return Resume.model_validate(data)
    except ValidationError as e:
        raise ValueError(f"Extracted data does not match Resume schema: {e}") from e

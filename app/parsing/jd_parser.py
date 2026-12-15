import json
import logging
from pydantic import ValidationError

from app.llm.client import get_llm_client
from app.models.schemas import JobDescription

LOGGER = logging.getLogger("resumeiq.parsing.jd")


def parse_job_description_text(text: str) -> JobDescription:
    """Parse raw job description text into structured JobDescription schema."""
    if not text.strip():
        raise ValueError("Job-description text cannot be empty.")

    system_prompt = """You are a job description extraction system.
Extract structured information into valid JSON according to the schema:
{
  "title": "...",
  "company": "...",
  "raw_text": "...",
  "required_skills": ["..."],
  "preferred_skills": ["..."],
  "responsibilities": ["..."]
}"""

    user_prompt = f"Parse the following job description:\n\n{text}"
    client = get_llm_client()
    data = client.generate_json(system_prompt, user_prompt)
    if "raw_text" not in data or not data["raw_text"]:
        data["raw_text"] = text
    try:
        return JobDescription.model_validate(data)
    except ValidationError as e:
        raise ValueError(f"Extracted data does not match JobDescription schema: {e}") from e

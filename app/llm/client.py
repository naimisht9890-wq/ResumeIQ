import json
import logging
import os
from pathlib import Path
from typing import Any

from groq import APIError, Groq

LOGGER = logging.getLogger("resumeiq.llm.client")
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def get_prompt_template(name: str) -> str:
    """Load a prompt template from app/llm/prompts/{name}.txt"""
    file_path = PROMPTS_DIR / f"{name}.txt"
    if file_path.exists():
        return file_path.read_text(encoding="utf-8").strip()
    return ""


class LLMClient:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
        self._client: Groq | None = None
        if self.api_key:
            self._client = Groq(api_key=self.api_key)

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self._client)

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_retries: int = 2,
    ) -> dict[str, Any]:
        """Call Groq chat completion enforcing json_object response format with retry."""
        if not self.is_configured:
            raise ValueError("GROQ_API_KEY is not configured in the environment.")

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                if not response.choices:
                    raise ValueError("Groq returned an empty choice list.")

                content = response.choices[0].message.content
                if not content:
                    raise ValueError("Groq returned empty text.")

                return json.loads(content)
            except (APIError, json.JSONDecodeError, ValueError) as error:
                last_error = error
                LOGGER.warning(f"LLM call attempt {attempt + 1} failed: {error}")

        raise ValueError(f"LLM structured generation failed after retries: {last_error}")


_DEFAULT_CLIENT = None


def get_llm_client() -> LLMClient:
    global _DEFAULT_CLIENT
    if _DEFAULT_CLIENT is None:
        _DEFAULT_CLIENT = LLMClient()
    return _DEFAULT_CLIENT

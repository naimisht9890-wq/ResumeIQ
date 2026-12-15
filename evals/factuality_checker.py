import re
from dataclasses import dataclass, field
import json
from pathlib import Path
from app.models.schemas import Resume
from app.services.skill_matching import contains_term, normalize_text, resume_search_text

METRIC_REGEX = re.compile(r"(?<!\w)(?:\$?\d+(?:[.,]\d+)?\s*(?:%|k|m|b|x)?)(?!\w)", re.IGNORECASE)
WORD_REGEX = re.compile(r"\b[a-zA-Z]{3,}\b")
TAXONOMY_FILE = Path(__file__).resolve().parents[1] / "knowledge_base" / "role_taxonomy" / "rules.json"


@dataclass
class FactualityCheckResult:
    is_factual: bool
    violations: list[str] = field(default_factory=list)


def extract_source_facts(resume: Resume) -> set[str]:
    """Extract all words, numbers, and tokens present in the source resume."""
    facts = set()
    text_corpus = []

    if resume.summary:
        text_corpus.append(resume.summary)
    for skill in resume.skills:
        text_corpus.append(skill)
    for cert in resume.certifications:
        text_corpus.append(cert)
    for exp in resume.experience:
        if exp.company:
            text_corpus.append(exp.company)
        if exp.title:
            text_corpus.append(exp.title)
        text_corpus.extend(exp.bullets)
    for proj in resume.projects:
        if proj.name:
            text_corpus.append(proj.name)
        if proj.description:
            text_corpus.append(proj.description)
        text_corpus.extend(proj.bullets)
    for edu in resume.education:
        if edu.school:
            text_corpus.append(edu.school)
        if edu.degree:
            text_corpus.append(edu.degree)

    full_text = " ".join(text_corpus).lower()

    # Extract all metrics
    for m in METRIC_REGEX.findall(full_text):
        facts.add(m.strip())

    # Extract all words
    for w in WORD_REGEX.findall(full_text):
        facts.add(w.strip())

    return facts


def verify_text_factuality(generated_text: str, source_resume: Resume) -> FactualityCheckResult:
    """Verify that generated text does not fabricate numbers or new claims."""
    source_facts = extract_source_facts(source_resume)
    violations = []

    # Check metrics
    gen_metrics = METRIC_REGEX.findall(generated_text.lower())
    for m in gen_metrics:
        clean_m = m.strip()
        if clean_m and clean_m not in source_facts:
            # Check if just raw digits match
            digits = re.sub(r"[^\d]", "", clean_m)
            if digits and not any(digits in sf for sf in source_facts):
                violations.append(f"Fabricated metric/number detected: '{clean_m}'")

    source_text = normalize_text(resume_search_text(source_resume))
    generated_normalized = normalize_text(generated_text)
    for skill in _known_skill_terms():
        if (
            contains_term(generated_normalized, skill)
            and not contains_term(source_text, skill)
        ):
            violations.append(f"Unsupported skill or tool mentioned: '{skill}'")

    unique_violations = list(dict.fromkeys(violations))
    return FactualityCheckResult(
        is_factual=len(unique_violations) == 0,
        violations=unique_violations,
    )


def _known_skill_terms() -> set[str]:
    try:
        records = json.loads(TAXONOMY_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    terms: set[str] = set()
    for record in records if isinstance(records, list) else []:
        synonyms = record.get("synonyms", {})
        for skill in record.get("required_skills", []) + record.get("preferred_skills", []):
            normalized = normalize_text(skill)
            if normalized:
                terms.add(normalized)
            for alias in synonyms.get(skill.lower(), []):
                alias_normalized = normalize_text(alias)
                if alias_normalized:
                    terms.add(alias_normalized)
    return terms

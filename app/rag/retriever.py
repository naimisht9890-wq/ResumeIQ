import json
import logging
from pathlib import Path
from typing import Any
import numpy as np

from app.models.schemas import Citation
from app.rag.embed import embed_texts
from app.rag.rerank import rerank_chunks

LOGGER = logging.getLogger("resumeiq.rag.retriever")

ROOT_DIR = Path(__file__).resolve().parents[2]
KB_DIR = ROOT_DIR / "knowledge_base"
LEGACY_KB = ROOT_DIR / "knowledge" / "resume_best_practices.json"

_ALL_CHUNKS: list[dict[str, Any]] = []
_EMBEDDINGS: np.ndarray | None = None


def load_all_corpora() -> list[dict[str, Any]]:
    """Load and index all rules from knowledge_base/ directories and legacy knowledge."""
    global _ALL_CHUNKS, _EMBEDDINGS
    chunks: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    # 1. Load from knowledge_base/*
    if KB_DIR.exists():
        for json_file in KB_DIR.rglob("*.json"):
            try:
                with json_file.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for item in data:
                            rule_id = item.get("rule_id") or str(len(chunks))
                            if rule_id not in seen_ids:
                                seen_ids.add(rule_id)
                                chunks.append(item)
            except Exception as e:
                LOGGER.error(f"Error loading {json_file}: {e}")

    # 2. Load legacy knowledge file if present
    if LEGACY_KB.exists():
        try:
            with LEGACY_KB.open("r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        rule_id = item.get("rule_id")
                        if rule_id and rule_id not in seen_ids:
                            seen_ids.add(rule_id)
                            chunks.append(item)
        except Exception as e:
            LOGGER.error(f"Error loading legacy knowledge: {e}")

    _ALL_CHUNKS = chunks
    if chunks:
        texts = [c.get("text") or c.get("exemplar") or json.dumps(c) for c in chunks]
        _EMBEDDINGS = embed_texts(texts)
    else:
        _EMBEDDINGS = np.empty((0, 384), dtype=np.float32)

    return _ALL_CHUNKS


def hybrid_retrieve(
    query: str,
    corpora: list[str] | None = None,
    categories: list[str] | None = None,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    Hybrid retrieval: filter by corpus/category, compute semantic + BM25 score, rerank.
    """
    global _ALL_CHUNKS, _EMBEDDINGS
    if not _ALL_CHUNKS:
        load_all_corpora()

    if not _ALL_CHUNKS or not query.strip():
        return []

    # Filter candidates
    candidate_indices = []
    for idx, chunk in enumerate(_ALL_CHUNKS):
        source = chunk.get("source", "")
        category = chunk.get("category", "")
        if corpora and source and source not in corpora:
            continue
        if categories and category and category not in categories:
            continue
        candidate_indices.append(idx)

    if not candidate_indices:
        # Relax category filter if too narrow
        candidate_indices = list(range(len(_ALL_CHUNKS)))

    # Semantic similarity
    query_vec = embed_texts([query])[0]
    candidate_scores = []
    query_tokens = set(query.lower().split())

    for idx in candidate_indices:
        chunk = _ALL_CHUNKS[idx]
        chunk_text = (chunk.get("text") or chunk.get("exemplar") or json.dumps(chunk)).lower()

        # Dense score
        if _EMBEDDINGS is not None and len(_EMBEDDINGS) > idx:
            dense_score = float(np.dot(query_vec, _EMBEDDINGS[idx]))
        else:
            dense_score = 0.0

        # Sparse keyword score
        chunk_tokens = set(chunk_text.split())
        token_overlap = len(query_tokens.intersection(chunk_tokens)) / max(len(query_tokens), 1)

        hybrid_score = 0.6 * dense_score + 0.4 * token_overlap
        chunk_copy = dict(chunk)
        chunk_copy["retrieval_score"] = hybrid_score
        candidate_scores.append(chunk_copy)

    # Rerank
    reranked = rerank_chunks(query, candidate_scores, top_k=top_k)
    return reranked


def citations_from_chunks(chunks: list[dict[str, Any]], note_prefix: str = "") -> list[Citation]:
    """Convert retrieved chunks into Citation schema objects."""
    citations = []
    seen = set()
    for chunk in chunks:
        rule_id = chunk.get("rule_id", "GENERIC-GUIDELINE")
        if rule_id in seen:
            continue
        seen.add(rule_id)
        citations.append(
            Citation(
                rule_id=rule_id,
                source=chunk.get("source", "knowledge_base"),
                note=f"{note_prefix}{chunk.get('text') or chunk.get('exemplar') or rule_id}",
            )
        )
    return citations

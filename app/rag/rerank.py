from typing import Any


def rerank_chunks(
    query: str,
    chunks: list[dict[str, Any]],
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    Rerank retrieved chunks based on exact keyword overlap, severity, and relevancy.
    """
    if not chunks:
        return []

    query_tokens = set(query.lower().split())

    def score_chunk(chunk: dict[str, Any]) -> float:
        base_score = float(chunk.get("retrieval_score", 0.5))
        text = str(chunk.get("text", "")).lower()
        chunk_tokens = set(text.split())

        # Overlap bonus
        overlap = len(query_tokens.intersection(chunk_tokens))
        overlap_boost = min(overlap * 0.05, 0.4)

        # Severity boost
        severity = chunk.get("severity", "medium")
        severity_boost = 0.15 if severity == "critical" else (0.1 if severity == "high" else 0.0)

        return base_score + overlap_boost + severity_boost

    ranked = sorted(chunks, key=score_chunk, reverse=True)
    return ranked[:top_k]

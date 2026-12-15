import json
import logging
from pathlib import Path
from typing import Any
import numpy as np

LOGGER = logging.getLogger("resumeiq.rag.embed")

_MODEL = None


def get_embedding_model():
    global _MODEL
    if _MODEL is None:
        try:
            from sentence_transformers import SentenceTransformer
            _MODEL = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as e:
            LOGGER.warning(f"Could not load sentence-transformers: {e}. Falling back to token hash embedding.")
            _MODEL = "fallback"
    return _MODEL


def embed_texts(texts: list[str]) -> np.ndarray:
    """Embed a list of text strings into normalized vectors."""
    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = get_embedding_model()
    if model != "fallback" and hasattr(model, "encode"):
        embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
        return embeddings.astype(np.float32)

    # Deterministic token-hash embedding fallback for offline / speed
    dim = 384
    vectors = np.zeros((len(texts), dim), dtype=np.float32)
    for i, text in enumerate(texts):
        tokens = text.lower().split()
        if not tokens:
            continue
        for token in tokens:
            idx = hash(token) % dim
            vectors[i, idx] += 1.0
        norm = np.linalg.norm(vectors[i])
        if norm > 0:
            vectors[i] /= norm
    return vectors

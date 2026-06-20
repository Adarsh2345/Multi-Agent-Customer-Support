"""Embeddings — local HuggingFace sentence-transformers, no API key required."""

from __future__ import annotations

from langchain_huggingface import HuggingFaceEmbeddings

from app.config import settings

_embeddings: HuggingFaceEmbeddings | None = None


def get_embeddings() -> HuggingFaceEmbeddings:
    """Return a module-level singleton HuggingFace embeddings instance."""
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
        )
    return _embeddings

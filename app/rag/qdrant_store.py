"""Qdrant vector store helpers: collection management and retrieval."""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from app.config import settings
from app.rag.embeddings import get_embeddings

logger = logging.getLogger(__name__)

_qdrant_client: QdrantClient | None = None
_vector_store: QdrantVectorStore | None = None


def get_qdrant_client() -> QdrantClient:
    """Return a module-level singleton Qdrant client."""
    global _qdrant_client
    if _qdrant_client is None:
        kwargs: dict[str, Any] = {"url": settings.qdrant_url}
        if settings.qdrant_api_key:
            kwargs["api_key"] = settings.qdrant_api_key
        _qdrant_client = QdrantClient(**kwargs)
    return _qdrant_client


def ensure_collection(vector_size: int = 384) -> None:
    """Create the Qdrant collection if it does not already exist."""
    client = get_qdrant_client()
    existing = {c.name for c in client.get_collections().collections}
    if settings.qdrant_collection not in existing:
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        logger.info("Created Qdrant collection '%s'", settings.qdrant_collection)
    else:
        logger.info("Qdrant collection '%s' already exists", settings.qdrant_collection)


def get_vector_store() -> QdrantVectorStore:
    """Return a module-level singleton LangChain QdrantVectorStore."""
    global _vector_store
    if _vector_store is None:
        ensure_collection()
        _vector_store = QdrantVectorStore(
            client=get_qdrant_client(),
            collection_name=settings.qdrant_collection,
            embedding=get_embeddings(),
        )
    return _vector_store


def ingest_documents(docs: list[Document]) -> int:
    """
    Embed and upsert *docs* into the Qdrant collection.

    Returns the number of documents stored.
    """
    store = get_vector_store()
    store.add_documents(docs)
    logger.info("Ingested %d document chunks into Qdrant", len(docs))
    return len(docs)


def retrieve(query: str) -> list[tuple[Document, float]]:
    """
    Retrieve the top-K chunks above the score threshold for *query*.

    Returns a list of (Document, score) tuples sorted by score descending.
    """
    store = get_vector_store()
    results: list[tuple[Document, float]] = store.similarity_search_with_relevance_scores(
        query,
        k=settings.retrieval_top_k,
        score_threshold=settings.retrieval_score_threshold,
    )
    return results

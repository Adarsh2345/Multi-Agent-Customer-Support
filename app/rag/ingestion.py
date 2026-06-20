"""PDF ingestion pipeline: load → chunk → embed → store in Qdrant."""

from __future__ import annotations

import logging
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from app.config import settings
from app.rag.qdrant_store import ingest_documents

logger = logging.getLogger(__name__)


def _get_splitter() -> RecursiveCharacterTextSplitter:
    """Build a token-aware text splitter from config."""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def load_and_chunk_pdf(pdf_path: str | Path) -> list[Document]:
    """
    Load a PDF file and split it into overlapping chunks.

    Args:
        pdf_path: Absolute or relative path to the PDF.

    Returns:
        List of LangChain Document chunks with source metadata.
    """
    path = Path(pdf_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    loader = PyPDFLoader(str(path))
    pages = loader.load()
    logger.info("Loaded %d pages from '%s'", len(pages), path.name)

    splitter = _get_splitter()
    chunks = splitter.split_documents(pages)

    # Enrich metadata
    for i, chunk in enumerate(chunks):
        chunk.metadata["source"] = path.name
        chunk.metadata["chunk_index"] = i

    logger.info("Split into %d chunks (size=%d, overlap=%d)",
                len(chunks), settings.chunk_size, settings.chunk_overlap)
    return chunks


def ingest_pdf(pdf_path: str | Path) -> int:
    """
    Full pipeline: load PDF → chunk → embed → store in Qdrant.

    Returns the number of chunks ingested.
    """
    chunks = load_and_chunk_pdf(pdf_path)
    return ingest_documents(chunks)


def ingest_pdfs_from_dir(directory: str | Path) -> int:
    """
    Ingest all PDF files found in *directory*.

    Returns total chunks ingested across all files.
    """
    directory = Path(directory).resolve()
    pdf_files = list(directory.glob("*.pdf"))
    if not pdf_files:
        logger.warning("No PDF files found in '%s'", directory)
        return 0

    total = 0
    for pdf_file in pdf_files:
        try:
            n = ingest_pdf(pdf_file)
            total += n
            logger.info("Ingested '%s': %d chunks", pdf_file.name, n)
        except Exception as exc:
            logger.error("Failed to ingest '%s': %s", pdf_file.name, exc)

    return total

"""Pydantic request/response models for the FastAPI endpoints."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# POST /chat
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Unique session identifier for conversation continuity.")
    message: str = Field(..., min_length=1, max_length=4000, description="Customer's message.")


class RetrievedChunk(BaseModel):
    content: str
    source: str
    score: float


class ChatResponse(BaseModel):
    session_id: str
    response: str = Field(..., description="Final message to display to the customer.")
    escalated: bool = Field(..., description="Whether the conversation was escalated to a human agent.")
    intent: str
    urgency: str
    sentiment: str
    confidence: float | None = Field(None, description="Resolver confidence score (None if escalated by triage).")
    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# POST /ingest
# ---------------------------------------------------------------------------

class IngestResponse(BaseModel):
    chunks_ingested: int
    files_processed: int
    message: str


# ---------------------------------------------------------------------------
# GET /history/{session_id}
# ---------------------------------------------------------------------------

class HistoryMessage(BaseModel):
    role: str
    content: str
    created_at: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
    total: int


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str
    version: str
    services: dict[str, str]


# ---------------------------------------------------------------------------
# POST /evaluate
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# GET /kb-gaps
# ---------------------------------------------------------------------------

class KBGapItem(BaseModel):
    question: str
    intent: str
    hit_count: int
    min_confidence: float
    gap_reason: str
    first_seen: str
    last_seen: str


class KBGapsResponse(BaseModel):
    total: int
    gaps: list[KBGapItem]


# ---------------------------------------------------------------------------
# POST /evaluate
# ---------------------------------------------------------------------------

class EvalRequest(BaseModel):
    limit: int | None = Field(None, description="Evaluate only the first N samples. None = all 20.")


class EvalSample(BaseModel):
    question: str
    answer: str
    ground_truth: str
    faithfulness: float
    context_precision: float
    context_recall: float
    answer_relevancy: float


class EvalResponse(BaseModel):
    scores: dict[str, float] = Field(..., description="Aggregate metric scores.")
    overall: float = Field(..., description="Mean of all metrics.")
    num_samples: int
    per_sample: list[EvalSample]

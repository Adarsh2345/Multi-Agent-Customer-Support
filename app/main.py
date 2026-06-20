"""
FastAPI application entry point.

Endpoints:
  POST /chat                  — Run the multi-agent support pipeline
  POST /ingest                — Ingest PDF files into the Qdrant knowledge base
  GET  /history/{session_id}  — Retrieve conversation history from Supabase
  GET  /health                — Health check for all services
"""

from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from app.api.models import (
    ChatRequest,
    ChatResponse,
    HistoryMessage,
    HistoryResponse,
    IngestResponse,
    HealthResponse,
    RetrievedChunk,
    EvalRequest,
    EvalResponse,
    EvalSample,
    KBGapItem,
    KBGapsResponse,
)
from app.config import settings

# Wire LangSmith tracing before any LangGraph/LangChain imports resolve
os.environ.setdefault("LANGCHAIN_TRACING_V2", settings.langchain_tracing_v2)
os.environ.setdefault("LANGCHAIN_API_KEY", settings.langchain_api_key)
os.environ.setdefault("LANGCHAIN_PROJECT", settings.langchain_project)

from app.db.supabase_client import get_history, get_last_n_turns, save_message, get_kb_gaps
from app.graph.graph import support_graph
from app.graph.state import SupportState
from app.rag.ingestion import ingest_pdf

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ShopEasy Multi-Agent Customer Support API",
    description=(
        "LangGraph-powered customer support system with Triage, Resolver (RAG), "
        "and Escalation agents backed by Qdrant and Supabase."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# POST /chat
# ---------------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse, summary="Send a customer message through the agent pipeline")
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Run the full multi-agent pipeline for a customer message.

    1. Loads conversation history from Supabase.
    2. Runs Triage → Resolver/Escalation via LangGraph.
    3. Persists the new user turn and agent response to Supabase.
    4. Returns the structured response.
    """
    logger.info("[/chat] session=%s message='%s'", request.session_id, request.message[:80])

    # Load memory
    history = get_last_n_turns(request.session_id)

    # Build initial state
    initial_state: SupportState = {
        "session_id": request.session_id,
        "user_message": request.message,
        "history": history,
        # Pre-populate with safe defaults — agents will overwrite
        "intent": "",
        "urgency": "medium",
        "sentiment": "neutral",
        "requires_human": False,
        "retrieved_chunks": [],
        "answer": "",
        "confidence": 1.0,
        "handoff_summary": "",
        "escalated": False,
        "slack_ts": None,
        "final_response": "",
    }

    try:
        final_state: SupportState = support_graph.invoke(initial_state)
    except Exception as exc:
        logger.exception("[/chat] Graph execution failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {exc}")

    # Persist turns to Supabase
    try:
        save_message(
            request.session_id,
            role="user",
            content=request.message,
            metadata={"intent": final_state.get("intent", ""), "urgency": final_state.get("urgency", "")},
        )
        save_message(
            request.session_id,
            role="assistant",
            content=final_state.get("final_response", ""),
            metadata={
                "escalated": final_state.get("escalated", False),
                "confidence": final_state.get("confidence"),
                "intent": final_state.get("intent", ""),
            },
        )
    except Exception as exc:
        logger.warning("[/chat] Failed to persist messages: %s", exc)

    chunks = [
        RetrievedChunk(
            content=c.get("content", ""),
            source=c.get("source", "unknown"),
            score=float(c.get("score", 0.0)),
        )
        for c in final_state.get("retrieved_chunks", [])
    ]

    return ChatResponse(
        session_id=request.session_id,
        response=final_state.get("final_response", ""),
        escalated=final_state.get("escalated", False),
        intent=final_state.get("intent", "unknown"),
        urgency=final_state.get("urgency", "medium"),
        sentiment=final_state.get("sentiment", "neutral"),
        confidence=final_state.get("confidence"),
        retrieved_chunks=chunks,
    )


# ---------------------------------------------------------------------------
# POST /ingest
# ---------------------------------------------------------------------------

@app.post("/ingest", response_model=IngestResponse, summary="Ingest PDF files into the knowledge base")
async def ingest(files: list[UploadFile] = File(...)) -> IngestResponse:
    """
    Accept one or more PDF uploads, chunk them, embed, and store in Qdrant.

    Each file is saved to a temporary location, processed, then cleaned up.
    """
    if not files:
        raise HTTPException(status_code=400, detail="At least one PDF file is required.")

    tmp_dir = Path("/tmp/support_ingest")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    total_chunks = 0
    processed = 0
    errors: list[str] = []

    for upload in files:
        if not upload.filename or not upload.filename.lower().endswith(".pdf"):
            errors.append(f"Skipped '{upload.filename}': not a PDF")
            continue

        tmp_path = tmp_dir / f"{uuid.uuid4().hex}_{upload.filename}"
        try:
            content = await upload.read()
            tmp_path.write_bytes(content)
            n = ingest_pdf(tmp_path)
            total_chunks += n
            processed += 1
            logger.info("[/ingest] Ingested '%s': %d chunks", upload.filename, n)
        except Exception as exc:
            logger.error("[/ingest] Failed '%s': %s", upload.filename, exc)
            errors.append(f"Error processing '{upload.filename}': {exc}")
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    message = f"Processed {processed} file(s), {total_chunks} chunks ingested."
    if errors:
        message += " Errors: " + "; ".join(errors)

    return IngestResponse(
        chunks_ingested=total_chunks,
        files_processed=processed,
        message=message,
    )


# ---------------------------------------------------------------------------
# GET /history/{session_id}
# ---------------------------------------------------------------------------

@app.get(
    "/history/{session_id}",
    response_model=HistoryResponse,
    summary="Retrieve conversation history for a session",
)
async def history(session_id: str, limit: int = 50) -> HistoryResponse:
    """
    Return up to *limit* messages for the given session, ordered chronologically.
    """
    try:
        rows = get_history(session_id, limit=limit)
    except Exception as exc:
        logger.error("[/history] Failed for session '%s': %s", session_id, exc)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}")

    messages = [
        HistoryMessage(
            role=r["role"],
            content=r["content"],
            created_at=str(r.get("created_at", "")),
            metadata=r.get("metadata") or {},
        )
        for r in rows
    ]

    return HistoryResponse(
        session_id=session_id,
        messages=messages,
        total=len(messages),
    )


# ---------------------------------------------------------------------------
# GET /kb-gaps
# ---------------------------------------------------------------------------

@app.get("/kb-gaps", response_model=KBGapsResponse, summary="Retrieve aggregated KB gap report")
async def kb_gaps(limit: int = 50) -> KBGapsResponse:
    """
    Return questions the resolver could not answer confidently, ranked by
    how often they were asked. Use this to identify what content to add
    to the knowledge base.
    """
    try:
        gaps = get_kb_gaps(limit=limit)
    except Exception as exc:
        logger.error("[/kb-gaps] Failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Database error: {exc}")

    return KBGapsResponse(
        total=len(gaps),
        gaps=[KBGapItem(**g) for g in gaps],
    )


# ---------------------------------------------------------------------------
# POST /evaluate
# ---------------------------------------------------------------------------

@app.post("/evaluate", response_model=EvalResponse, summary="Run RAGAS evaluation on the RAG pipeline")
async def evaluate_rag(request: EvalRequest) -> EvalResponse:
    """
    Run the RAGAS evaluation pipeline against the ground truth dataset.

    Computes: faithfulness, answer_relevancy, context_precision, context_recall.
    This is a slow endpoint (calls Gemini once per sample) — use limit to test quickly.
    """
    try:
        from app.rag.evaluator import run_evaluation
        result = run_evaluation(limit=request.limit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.exception("[/evaluate] Evaluation failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Evaluation error: {exc}")

    return EvalResponse(
        scores=result["scores"],
        overall=result["overall"],
        num_samples=result["num_samples"],
        per_sample=[EvalSample(**s) for s in result["per_sample"]],
    )


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, summary="Service health check")
async def health() -> HealthResponse:
    """Check connectivity to Qdrant and Supabase."""
    service_status: dict[str, str] = {}

    # Qdrant
    try:
        from app.rag.qdrant_store import get_qdrant_client
        client = get_qdrant_client()
        client.get_collections()
        service_status["qdrant"] = "ok"
    except Exception as exc:
        service_status["qdrant"] = f"error: {exc}"

    # Supabase
    try:
        from app.db.supabase_client import get_supabase
        sb = get_supabase()
        sb.table("conversations").select("id").limit(1).execute()
        service_status["supabase"] = "ok"
    except Exception as exc:
        service_status["supabase"] = f"error: {exc}"

    overall = "ok" if all(v == "ok" for v in service_status.values()) else "degraded"

    return HealthResponse(
        status=overall,
        version="1.0.0",
        services=service_status,
    )

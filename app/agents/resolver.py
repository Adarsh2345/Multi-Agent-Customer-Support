"""
Resolver Agent — RAG over Qdrant to answer customer questions.

Escalates to the Escalation agent when confidence < threshold.
Uses Gemini via LangChain with structured JSON output.
"""

from __future__ import annotations

import json
import logging

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from pathlib import Path

from app.config import settings
from app.graph.state import SupportState
from app.rag.qdrant_store import retrieve
from app.utils.rate_limiter import gemini_wait

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "resolver.txt").read_text(encoding="utf-8")


def _format_chunks(chunks: list[tuple]) -> str:
    if not chunks:
        return "No relevant knowledge base articles found."
    lines = []
    for i, (doc, score) in enumerate(chunks, 1):
        lines.append(
            f"[Excerpt {i} | Source: {doc.metadata.get('source', 'unknown')} | Score: {score:.3f}]\n"
            f"{doc.page_content.strip()}"
        )
    return "\n\n---\n\n".join(lines)


def _build_prompt(state: dict, context: str) -> str:
    history_block = ""
    if state.get("history"):
        lines = [f"{m['role'].upper()}: {m['content']}" for m in state["history"][-6:]]
        history_block = "Recent conversation:\n" + "\n".join(lines) + "\n\n"

    return (
        f"{history_block}"
        f"Customer question: {state['user_message']}\n"
        f"Detected intent: {state.get('intent', 'unknown')}\n\n"
        f"Knowledge base context:\n{context}\n\n"
        "Answer the customer's question based on the context above. "
        "Respond with JSON only."
    )


def _call_gemini(prompt: str) -> dict:
    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0.3,
    )
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]
    gemini_wait()
    response = llm.invoke(messages)
    text = response.content.strip()
    # Strip markdown fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def run_resolver(state: SupportState) -> SupportState:
    logger.info("[Resolver] Processing session '%s' | intent='%s'", state["session_id"], state.get("intent"))

    try:
        raw_chunks = retrieve(state["user_message"])
    except Exception as exc:
        logger.error("[Resolver] Qdrant retrieval failed: %s", exc)
        raw_chunks = []

    context = _format_chunks(raw_chunks)
    retrieved_meta = [
        {
            "content": doc.page_content,
            "source": doc.metadata.get("source", "unknown"),
            "score": float(score),
        }
        for doc, score in raw_chunks
    ]

    logger.info("[Resolver] Retrieved %d chunks above threshold", len(raw_chunks))

    prompt = _build_prompt(state, context)

    try:
        result = _call_gemini(prompt)
    except Exception as exc:
        logger.error("[Resolver] LLM call failed: %s", exc)
        result = {
            "answer": "I'm having trouble looking that up right now. Let me connect you with a team member.",
            "confidence": 0.0,
            "sources_used": [],
            "escalation_reason": f"LLM error: {exc}",
        }

    confidence = float(result.get("confidence", 0.0))
    logger.info("[Resolver] confidence=%.2f", confidence)

    return {
        **state,
        "retrieved_chunks": retrieved_meta,
        "answer": result.get("answer", ""),
        "confidence": confidence,
    }

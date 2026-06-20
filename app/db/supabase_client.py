"""Supabase client and conversation memory helpers."""

from __future__ import annotations

import logging
from typing import Any

from supabase import create_client, Client

from app.config import settings

logger = logging.getLogger(__name__)

_client: Client | None = None


def get_supabase() -> Client:
    """Return a module-level singleton Supabase client."""
    global _client
    if _client is None:
        _client = create_client(settings.supabase_url, settings.supabase_service_key)
    return _client


# ---------------------------------------------------------------------------
# Conversation memory
# ---------------------------------------------------------------------------

def save_message(session_id: str, role: str, content: str, metadata: dict[str, Any] | None = None) -> None:
    """Persist a single chat turn to the conversations table."""
    client = get_supabase()
    client.table("conversations").insert(
        {
            "session_id": session_id,
            "role": role,
            "content": content,
            "metadata": metadata or {},
        }
    ).execute()


def get_history(session_id: str, limit: int | None = None) -> list[dict[str, Any]]:
    """
    Retrieve conversation history for a session ordered chronologically.

    Returns at most *limit* (defaults to settings.max_history_turns) turns.
    """
    n = limit if limit is not None else settings.max_history_turns
    client = get_supabase()
    response = (
        client.table("conversations")
        .select("role, content, created_at, metadata")
        .eq("session_id", session_id)
        .order("created_at", desc=False)
        .limit(n)
        .execute()
    )
    return response.data or []


def get_last_n_turns(session_id: str) -> list[dict[str, str]]:
    """
    Return the last N turns as a list of {role, content} dicts suitable for
    injection into an LLM prompt.
    """
    rows = get_history(session_id, limit=settings.max_history_turns)
    return [{"role": r["role"], "content": r["content"]} for r in rows]


# ---------------------------------------------------------------------------
# KB gap logging
# ---------------------------------------------------------------------------

def log_kb_gap(
    question: str,
    intent: str,
    confidence: float,
    session_id: str,
    gap_reason: str = "low_confidence",
) -> None:
    """
    Record a question the resolver could not answer confidently.

    gap_reason values:
      "no_chunks"      — Qdrant returned nothing above the score threshold
      "low_confidence" — chunks exist but LLM reported low confidence
      "no_chunks_and_low_confidence" — both conditions true

    Each low-confidence response is logged as a separate row. The
    GET /kb-gaps endpoint aggregates these into a ranked gap report.
    """
    client = get_supabase()
    try:
        client.table("kb_gaps").insert({
            "question": question,
            "intent": intent,
            "confidence": confidence,
            "session_id": session_id,
            "gap_reason": gap_reason,
        }).execute()
    except Exception as exc:
        logger.warning("[KB Gap] Failed to log gap: %s", exc)


def get_kb_gaps(limit: int = 50) -> list[dict[str, Any]]:
    """
    Return the most frequently seen KB gaps, aggregated by question.

    Groups identical questions, counts occurrences, and sorts by hit count
    descending so the most urgent gaps appear first.
    """
    client = get_supabase()
    response = (
        client.table("kb_gaps")
        .select("question, intent, confidence, gap_reason, created_at")
        .order("created_at", desc=True)
        .limit(500)   # fetch recent raw rows, aggregate in Python
        .execute()
    )
    rows = response.data or []

    # Aggregate: group by question, count hits, track min confidence + worst reason
    seen: dict[str, dict[str, Any]] = {}
    for row in rows:
        q = row["question"]
        if q not in seen:
            seen[q] = {
                "question": q,
                "intent": row["intent"],
                "hit_count": 0,
                "min_confidence": 1.0,
                "gap_reason": row.get("gap_reason", "low_confidence"),
                "first_seen": row["created_at"],
                "last_seen": row["created_at"],
            }
        entry = seen[q]
        entry["hit_count"] += 1
        entry["min_confidence"] = min(entry["min_confidence"], row["confidence"])
        entry["last_seen"] = row["created_at"]
        # Surface the most severe reason seen for this question
        reason = row.get("gap_reason", "low_confidence")
        if reason == "no_chunks" or entry["gap_reason"] == "no_chunks":
            entry["gap_reason"] = "no_chunks"

    gaps = sorted(seen.values(), key=lambda x: x["hit_count"], reverse=True)
    return gaps[:limit]


# ---------------------------------------------------------------------------
# Escalation logging
# ---------------------------------------------------------------------------

def log_escalation(
    session_id: str,
    reason: str,
    urgency: str,
    sentiment: str,
    handoff_summary: str,
    slack_ts: str | None = None,
) -> dict[str, Any]:
    """Insert an escalation record and return the created row."""
    client = get_supabase()
    response = (
        client.table("escalations")
        .insert(
            {
                "session_id": session_id,
                "reason": reason,
                "urgency": urgency,
                "sentiment": sentiment,
                "handoff_summary": handoff_summary,
                "slack_ts": slack_ts,
            }
        )
        .execute()
    )
    return response.data[0] if response.data else {}

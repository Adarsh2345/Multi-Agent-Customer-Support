"""LangGraph state definition shared across all agents."""

from __future__ import annotations

from typing import Annotated, Any
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


class SupportState(TypedDict):
    """
    Shared state flowing through the LangGraph StateGraph.

    Fields are populated progressively as each agent runs.
    """

    # Core input
    session_id: str
    user_message: str

    # Conversation memory (last N turns from Supabase)
    history: list[dict[str, str]]

    # --- Triage output ---
    intent: str          # e.g. "shipping_inquiry", "return_request", "payment_issue"
    urgency: str         # "low" | "medium" | "high" | "critical"
    sentiment: str       # "positive" | "neutral" | "negative" | "angry"
    requires_human: bool # True → skip Resolver, go straight to Escalation

    # --- Resolver output ---
    retrieved_chunks: list[dict[str, Any]]   # [{content, source, score}, ...]
    answer: str
    confidence: float    # 0.0–1.0; < threshold → escalate

    # --- Escalation output ---
    handoff_summary: str
    escalated: bool
    slack_ts: str | None   # Slack message timestamp for threading

    # --- Final response sent back to user ---
    final_response: str

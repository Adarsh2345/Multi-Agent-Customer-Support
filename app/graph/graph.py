"""
LangGraph StateGraph wiring the three support agents together.

Flow:
  START → triage → [escalation | resolver] → [escalation | finalize] → END

Routing logic:
  - After triage:    requires_human=True  → escalation
                     requires_human=False → resolver
  - After resolver:  confidence < threshold → escalation
                     confidence >= threshold → finalize
"""

from __future__ import annotations

import logging

from langgraph.graph import END, START, StateGraph

from app.agents.escalation import run_escalation
from app.agents.resolver import run_resolver
from app.agents.triage import run_triage
from app.config import settings
from app.db.supabase_client import log_kb_gap
from app.graph.state import SupportState

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Edge condition functions
# ---------------------------------------------------------------------------

def _route_after_triage(state: SupportState) -> str:
    """Direct to escalation immediately if triage flagged requires_human."""
    if state.get("intent") == "out_of_scope":
        logger.info("[Graph] Triage → Deflect (out_of_scope)")
        return "deflect"
    if state.get("requires_human", False):
        logger.info("[Graph] Triage → Escalation (requires_human=True)")
        return "escalation"
    logger.info("[Graph] Triage → Resolver")
    return "resolver"


def _route_after_resolver(state: SupportState) -> str:
    """
    Escalate if the resolver could not answer confidently.

    Gap detection uses two objective signals rather than relying solely on
    the LLM's self-reported confidence:

      1. No chunks retrieved — Qdrant found nothing above the score threshold,
         meaning the KB has no relevant content for this question at all.
      2. Low LLM confidence — chunks exist but the LLM flagged them as
         insufficient to answer the question (confidence < threshold).

    Both conditions are logged separately so the gap report can distinguish
    "content completely missing" from "content exists but is incomplete".
    """
    confidence = state.get("confidence", 0.0)
    no_chunks = len(state.get("retrieved_chunks", [])) == 0

    is_gap = no_chunks or confidence < settings.resolver_confidence_threshold

    if is_gap:
        if no_chunks and confidence < settings.resolver_confidence_threshold:
            gap_reason = "no_chunks_and_low_confidence"
        elif no_chunks:
            gap_reason = "no_chunks"
        else:
            gap_reason = "low_confidence"

        logger.info(
            "[Graph] Resolver → Escalation | reason=%s confidence=%.2f chunks=%d",
            gap_reason, confidence, len(state.get("retrieved_chunks", [])),
        )
        try:
            log_kb_gap(
                question=state.get("user_message", ""),
                intent=state.get("intent", "unknown"),
                confidence=confidence,
                session_id=state.get("session_id", ""),
                gap_reason=gap_reason,
            )
        except Exception as exc:
            logger.warning("[Graph] KB gap logging failed: %s", exc)
        return "escalation"

    logger.info("[Graph] Resolver → Finalize (confidence=%.2f)", confidence)
    return "finalize"


# ---------------------------------------------------------------------------
# Finalize node (sets final_response from resolver answer)
# ---------------------------------------------------------------------------

def _deflect(state: SupportState) -> SupportState:
    """Return a polite out-of-scope response without escalating."""
    return {
        **state,
        "final_response": "Hi! I don't know you personally, but I'm happy to help with any queries you have about your orders, shipping, returns, or payments. What can I assist you with?",
        "escalated": False,
        "retrieved_chunks": [],
        "answer": "",
        "confidence": 1.0,
        "handoff_summary": "",
        "slack_ts": None,
    }


def _finalize(state: SupportState) -> SupportState:
    """Copy resolver answer to final_response and mark as not escalated."""
    return {
        **state,
        "final_response": state.get("answer") or "I'm sorry, I couldn't find an answer. Please try rephrasing your question.",
        "escalated": False,
        "handoff_summary": "",
        "slack_ts": None,
    }


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    """Construct and compile the LangGraph StateGraph."""
    builder = StateGraph(SupportState)

    # Nodes
    builder.add_node("triage", run_triage)
    builder.add_node("resolver", run_resolver)
    builder.add_node("escalation", run_escalation)
    builder.add_node("finalize", _finalize)
    builder.add_node("deflect", _deflect)

    # Edges
    builder.add_edge(START, "triage")

    builder.add_conditional_edges(
        "triage",
        _route_after_triage,
        {"deflect": "deflect", "escalation": "escalation", "resolver": "resolver"},
    )

    builder.add_conditional_edges(
        "resolver",
        _route_after_resolver,
        {"escalation": "escalation", "finalize": "finalize"},
    )

    builder.add_edge("deflect", END)
    builder.add_edge("escalation", END)
    builder.add_edge("finalize", END)

    return builder.compile()


# Module-level compiled graph singleton
support_graph = build_graph()

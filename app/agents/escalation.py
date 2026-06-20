"""
Escalation Agent — generates a handoff summary, logs to Supabase, pings Slack.

Triggered when:
  - Triage sets requires_human=True, OR
  - Resolver confidence < settings.resolver_confidence_threshold
"""

from __future__ import annotations

import json
import logging

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from pathlib import Path

from app.config import settings
from app.db.supabase_client import log_escalation
from app.graph.state import SupportState
from app.services.slack import post_escalation_to_slack
from app.utils.rate_limiter import gemini_wait

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "escalation.txt").read_text(encoding="utf-8")


def _build_prompt(state: SupportState) -> str:
    history_block = ""
    if state.get("history"):
        lines = [f"{m['role'].upper()}: {m['content']}" for m in state["history"][-8:]]
        history_block = "Conversation history:\n" + "\n".join(lines) + "\n\n"

    kb_attempt = ""
    if state.get("answer"):
        kb_attempt = (
            f"Automated response attempted (confidence={state.get('confidence', 0):.2f}):\n"
            f"{state['answer']}\n\n"
        )

    return (
        f"{history_block}"
        f"Current customer message: {state['user_message']}\n\n"
        f"Triage classification:\n"
        f"  - Intent: {state.get('intent', 'unknown')}\n"
        f"  - Urgency: {state.get('urgency', 'unknown')}\n"
        f"  - Sentiment: {state.get('sentiment', 'unknown')}\n"
        f"  - Requires human: {state.get('requires_human', True)}\n\n"
        f"{kb_attempt}"
        "Generate the escalation handoff. Respond with JSON only."
    )


def run_escalation(state: SupportState) -> SupportState:
    logger.info("[Escalation] Escalating session '%s'", state["session_id"])

    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0.2,
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=_build_prompt(state)),
    ]

    try:
        gemini_wait()
        response = llm.invoke(messages)
        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        result: dict = json.loads(text.strip())
    except Exception as exc:
        logger.error("[Escalation] LLM call failed: %s", exc)
        result = {
            "handoff_summary": f"Automated escalation — LLM unavailable. Error: {exc}",
            "recommended_action": "Review conversation history and contact the customer.",
            "customer_facing_message": (
                "I'm connecting you with one of our team members right away. "
                "You'll hear from us within 1–2 hours. Thank you for your patience!"
            ),
            "escalation_reason": f"LLM error during escalation: {exc}",
        }

    handoff_summary = result["handoff_summary"]
    customer_message = result["customer_facing_message"]

    slack_ts: str | None = None
    try:
        slack_ts = post_escalation_to_slack(
            session_id=state["session_id"],
            urgency=state.get("urgency", "medium"),
            sentiment=state.get("sentiment", "neutral"),
            intent=state.get("intent", "unknown"),
            handoff_summary=handoff_summary,
            recommended_action=result["recommended_action"],
            customer_message=state["user_message"],
        )
    except Exception as exc:
        logger.warning("[Escalation] Slack notification failed: %s", exc)

    try:
        log_escalation(
            session_id=state["session_id"],
            reason=result["escalation_reason"],
            urgency=state.get("urgency", "medium"),
            sentiment=state.get("sentiment", "neutral"),
            handoff_summary=handoff_summary,
            slack_ts=slack_ts,
        )
        logger.info("[Escalation] Logged to Supabase for session '%s'", state["session_id"])
    except Exception as exc:
        logger.error("[Escalation] Supabase log failed: %s", exc)

    return {
        **state,
        "handoff_summary": handoff_summary,
        "escalated": True,
        "slack_ts": slack_ts,
        "final_response": customer_message,
    }

"""
Triage Agent — classifies user intent, urgency, and sentiment.

Uses Gemini via LangChain with structured JSON output.
Routes to Escalation immediately when requires_human=True.
"""

from __future__ import annotations

import json
import logging

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from pathlib import Path

from app.config import settings
from app.graph.state import SupportState
from app.utils.rate_limiter import gemini_wait

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "triage.txt").read_text(encoding="utf-8")


def _build_prompt(state: SupportState) -> str:
    history_block = ""
    if state.get("history"):
        lines = [f"{m['role'].upper()}: {m['content']}" for m in state["history"][-4:]]
        history_block = "\n\nRecent conversation history:\n" + "\n".join(lines)

    return (
        f"{history_block}\n\n"
        f"Current customer message:\n{state['user_message']}\n\n"
        "Classify this message. Respond with JSON only."
    )


def run_triage(state: SupportState) -> SupportState:
    logger.info("[Triage] Processing message for session '%s'", state["session_id"])

    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0.1,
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
        logger.error("[Triage] LLM call failed: %s", exc)
        result = {
            "intent": "other",
            "urgency": "high",
            "sentiment": "neutral",
            "requires_human": True,
            "reasoning": f"Triage failed with error: {exc}",
        }

    logger.info(
        "[Triage] intent=%s urgency=%s sentiment=%s requires_human=%s",
        result["intent"], result["urgency"], result["sentiment"], result["requires_human"],
    )

    return {
        **state,
        "intent": result["intent"],
        "urgency": result["urgency"],
        "sentiment": result["sentiment"],
        "requires_human": result["requires_human"],
    }

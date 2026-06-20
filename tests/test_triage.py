"""
Tests for app/agents/triage.py

Covers:
- _build_prompt() includes the customer message
- _build_prompt() includes recent history when present
- _build_prompt() omits history block when history is empty
- run_triage() correctly maps LLM JSON output to state fields
- run_triage() preserves existing state fields it does not own
- run_triage() falls back to safe defaults when the LLM call fails
- run_triage() correctly handles markdown-fenced JSON from Gemini
- run_triage() sets requires_human=True in the fallback (so the graph
  routes to escalation rather than leaving the customer unserved)
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from app.agents.triage import _build_prompt, run_triage


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _base_state(**overrides) -> dict:
    state = {
        "session_id": "session-triage-test",
        "user_message": "Where is my order?",
        "history": [],
    }
    state.update(overrides)
    return state


def _llm_response(**overrides) -> MagicMock:
    payload = {
        "intent": "order_status",
        "urgency": "medium",
        "sentiment": "neutral",
        "requires_human": False,
        "reasoning": "Customer is asking about order status.",
    }
    payload.update(overrides)
    mock = MagicMock()
    mock.content = json.dumps(payload)
    return mock


# ---------------------------------------------------------------------------
# _build_prompt
# ---------------------------------------------------------------------------

class TestBuildPrompt:
    def test_contains_user_message(self):
        """The customer's message must appear verbatim in the generated prompt."""
        state = _base_state(user_message="I need a refund immediately!")
        result = _build_prompt(state)
        assert "I need a refund immediately!" in result

    def test_history_included_when_present(self):
        """
        Up to the last 4 turns of conversation history are included so the
        triage LLM can classify follow-up messages in context.
        """
        state = _base_state(history=[
            {"role": "user", "content": "My package is late."},
            {"role": "assistant", "content": "I'm sorry to hear that."},
        ])
        result = _build_prompt(state)
        assert "My package is late." in result

    def test_no_history_block_when_empty(self):
        """When there is no history, the 'Recent conversation history' header
        must not appear — it would confuse the LLM with an empty section."""
        state = _base_state(history=[])
        result = _build_prompt(state)
        assert "Recent conversation history" not in result


# ---------------------------------------------------------------------------
# run_triage (integration — LLM mocked)
# ---------------------------------------------------------------------------

class TestRunTriage:
    def test_maps_llm_output_to_state(self):
        """
        run_triage() must extract intent, urgency, sentiment, and requires_human
        from the LLM JSON and write them into the returned state dict.
        """
        with patch("app.agents.triage.gemini_wait"), \
             patch("app.agents.triage.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = _llm_response(
                intent="return_request", urgency="high", sentiment="negative", requires_human=False
            )
            result = run_triage(_base_state())

        assert result["intent"] == "return_request"
        assert result["urgency"] == "high"
        assert result["sentiment"] == "negative"
        assert result["requires_human"] is False

    def test_preserves_existing_state_fields(self):
        """
        run_triage() must not drop fields it does not own (session_id,
        user_message, history). Other agents downstream depend on these.
        """
        with patch("app.agents.triage.gemini_wait"), \
             patch("app.agents.triage.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = _llm_response()
            result = run_triage(_base_state(session_id="keep-me", user_message="Hello"))

        assert result["session_id"] == "keep-me"
        assert result["user_message"] == "Hello"

    def test_fallback_on_llm_failure(self):
        """
        If the LLM call raises an exception, run_triage() must catch it and
        return safe default values. Critically, requires_human must be True
        so the graph escalates to a human rather than leaving the customer
        with no response.
        """
        with patch("app.agents.triage.gemini_wait"), \
             patch("app.agents.triage.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.side_effect = Exception("Network error")
            result = run_triage(_base_state())

        assert result["requires_human"] is True
        assert result["intent"] == "other"
        assert result["urgency"] == "high"

    def test_requires_human_true_when_llm_flags_it(self):
        """
        When the LLM returns requires_human=True (e.g. legal threat detected),
        the flag must be faithfully propagated so the graph routes to escalation.
        """
        with patch("app.agents.triage.gemini_wait"), \
             patch("app.agents.triage.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = _llm_response(
                requires_human=True, urgency="critical", sentiment="angry"
            )
            result = run_triage(_base_state(user_message="I will sue you!"))

        assert result["requires_human"] is True

    def test_markdown_fenced_json_is_parsed(self):
        """
        Gemini sometimes wraps its JSON in ```json ... ``` markdown fences.
        run_triage() must strip the fences and parse the JSON correctly.
        """
        fenced = MagicMock()
        fenced.content = '```json\n{"intent": "payment_issue", "urgency": "high", "sentiment": "angry", "requires_human": false, "reasoning": "payment"}\n```'

        with patch("app.agents.triage.gemini_wait"), \
             patch("app.agents.triage.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = fenced
            result = run_triage(_base_state())

        assert result["intent"] == "payment_issue"
        assert result["urgency"] == "high"

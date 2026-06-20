"""
Tests for app/agents/escalation.py

Covers:
- _build_prompt() includes customer message, intent, urgency, and sentiment
- _build_prompt() includes the prior resolver answer when one was attempted
- _build_prompt() includes conversation history when present
- run_escalation() sets escalated=True and final_response in returned state
- run_escalation() preserves original state fields
- run_escalation() continues gracefully when Slack notification fails
- run_escalation() continues gracefully when Supabase logging fails
- run_escalation() uses hardcoded fallback when LLM call fails
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from app.agents.escalation import _build_prompt, run_escalation


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _base_state(**overrides) -> dict:
    state = {
        "session_id": "session-escalation-test",
        "user_message": "This is unacceptable. I want to speak to a manager.",
        "history": [],
        "intent": "complaint",
        "urgency": "high",
        "sentiment": "angry",
        "requires_human": True,
        "answer": "",
        "confidence": 0.0,
        "retrieved_chunks": [],
    }
    state.update(overrides)
    return state


def _llm_response(**overrides) -> MagicMock:
    payload = {
        "handoff_summary": "Customer is angry and wants a manager.",
        "recommended_action": "Call the customer within 1 hour.",
        "customer_facing_message": "I'm connecting you with a team member right away.",
        "escalation_reason": "Customer requested human agent.",
    }
    payload.update(overrides)
    mock = MagicMock()
    mock.content = json.dumps(payload)
    return mock


def _patch_externals(llm_response=None, slack_return="T123", supabase_raises=False):
    """Context manager stack that mocks all external calls in run_escalation."""
    import contextlib

    @contextlib.contextmanager
    def _ctx():
        with patch("app.agents.escalation.gemini_wait"), \
             patch("app.agents.escalation.ChatGoogleGenerativeAI") as MockLLM, \
             patch("app.agents.escalation.post_escalation_to_slack", return_value=slack_return) as mock_slack, \
             patch("app.agents.escalation.log_escalation",
                   side_effect=Exception("DB error") if supabase_raises else None) as mock_log:
            MockLLM.return_value.invoke.return_value = llm_response or _llm_response()
            yield MockLLM, mock_slack, mock_log

    return _ctx()


# ---------------------------------------------------------------------------
# _build_prompt
# ---------------------------------------------------------------------------

class TestBuildPrompt:
    def test_contains_user_message(self):
        """The customer's exact message must appear in the handoff prompt."""
        state = _base_state(user_message="I demand a refund NOW.")
        result = _build_prompt(state)
        assert "I demand a refund NOW." in result

    def test_contains_triage_fields(self):
        """Intent, urgency, and sentiment from triage must all be in the prompt
        so the human agent receiving the handoff knows the full context."""
        state = _base_state(intent="complaint", urgency="critical", sentiment="angry")
        result = _build_prompt(state)
        assert "complaint" in result
        assert "critical" in result
        assert "angry" in result

    def test_includes_resolver_answer_when_present(self):
        """
        When the resolver attempted an answer before escalating (low confidence),
        that attempt should appear in the prompt so the human agent knows what
        was already tried and can avoid repeating it.
        """
        state = _base_state(answer="I tried to help but couldn't.", confidence=0.4)
        result = _build_prompt(state)
        assert "I tried to help but couldn't." in result

    def test_omits_kb_attempt_when_no_answer(self):
        """When there was no resolver attempt (direct triage escalation),
        the 'Automated response attempted' block must not appear."""
        state = _base_state(answer="")
        result = _build_prompt(state)
        assert "Automated response attempted" not in result

    def test_includes_history(self):
        """Recent conversation history must be included in the prompt."""
        state = _base_state(history=[
            {"role": "user", "content": "My order is 3 weeks late."},
            {"role": "assistant", "content": "I understand your frustration."},
        ])
        result = _build_prompt(state)
        assert "My order is 3 weeks late." in result


# ---------------------------------------------------------------------------
# run_escalation (integration — all external calls mocked)
# ---------------------------------------------------------------------------

class TestRunEscalation:
    def test_sets_escalated_true(self):
        """run_escalation() must always set escalated=True in the returned state."""
        with _patch_externals():
            result = run_escalation(_base_state())
        assert result["escalated"] is True

    def test_sets_final_response(self):
        """
        The customer_facing_message from the LLM must be written to
        final_response so the API layer can return it to the user.
        """
        with _patch_externals(llm_response=_llm_response(
            customer_facing_message="A team member will contact you shortly."
        )):
            result = run_escalation(_base_state())
        assert result["final_response"] == "A team member will contact you shortly."

    def test_preserves_original_state_fields(self):
        """run_escalation() must not drop fields set by earlier agents."""
        with _patch_externals():
            result = run_escalation(_base_state(session_id="keep-me", intent="complaint"))
        assert result["session_id"] == "keep-me"
        assert result["intent"] == "complaint"

    def test_continues_when_slack_fails(self):
        """
        A Slack notification failure must not crash the escalation or prevent
        the state from being returned. The customer should still get a response.
        """
        with patch("app.agents.escalation.gemini_wait"), \
             patch("app.agents.escalation.ChatGoogleGenerativeAI") as MockLLM, \
             patch("app.agents.escalation.post_escalation_to_slack",
                   side_effect=Exception("Slack is down")), \
             patch("app.agents.escalation.log_escalation"):
            MockLLM.return_value.invoke.return_value = _llm_response()
            result = run_escalation(_base_state())

        assert result["escalated"] is True
        assert result["slack_ts"] is None

    def test_continues_when_supabase_fails(self):
        """
        A Supabase logging failure must not crash escalation or affect the
        response returned to the customer — logging is best-effort.
        """
        with _patch_externals(supabase_raises=True):
            result = run_escalation(_base_state())

        assert result["escalated"] is True
        assert "final_response" in result

    def test_fallback_when_llm_fails(self):
        """
        If the LLM call itself fails, run_escalation() must use a hardcoded
        fallback message rather than propagating the exception. The customer
        must still receive a response and the state must still be valid.
        """
        with patch("app.agents.escalation.gemini_wait"), \
             patch("app.agents.escalation.ChatGoogleGenerativeAI") as MockLLM, \
             patch("app.agents.escalation.post_escalation_to_slack", return_value=None), \
             patch("app.agents.escalation.log_escalation"):
            MockLLM.return_value.invoke.side_effect = Exception("LLM unavailable")
            result = run_escalation(_base_state())

        assert result["escalated"] is True
        assert len(result["final_response"]) > 0

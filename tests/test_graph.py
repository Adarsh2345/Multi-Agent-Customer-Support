"""
Tests for app/graph/graph.py — routing logic

Covers:
- _route_after_triage() returns "escalation" when requires_human=True
- _route_after_triage() returns "resolver" when requires_human=False
- _route_after_resolver() returns "escalation" when confidence < threshold
- _route_after_resolver() returns "finalize" when confidence >= threshold
- _finalize() sets final_response from the resolver answer
- _finalize() sets escalated=False and clears handoff fields
- _finalize() uses fallback text when answer is missing

These tests cover only the pure routing functions and finalize node —
they do not invoke the compiled LangGraph (which would require all agents
to run). The graph wiring itself is validated by the routing unit tests.
"""

from __future__ import annotations

import pytest
from unittest.mock import patch

from app.graph.graph import _route_after_triage, _route_after_resolver, _finalize


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _state(**overrides) -> dict:
    base = {
        "session_id": "graph-test",
        "user_message": "test message",
        "history": [],
        "intent": "general_inquiry",
        "urgency": "low",
        "sentiment": "neutral",
        "requires_human": False,
        "answer": "Here is your answer.",
        "confidence": 0.85,
        "retrieved_chunks": [],
        "escalated": False,
        "handoff_summary": "",
        "slack_ts": None,
        "final_response": "",
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# _route_after_triage
# ---------------------------------------------------------------------------

class TestRouteAfterTriage:
    def test_routes_to_escalation_when_requires_human(self):
        """
        When triage sets requires_human=True (e.g. legal threat, account fraud),
        the graph must bypass the resolver entirely and go straight to escalation.
        """
        state = _state(requires_human=True)
        assert _route_after_triage(state) == "escalation"

    def test_routes_to_resolver_when_not_requires_human(self):
        """
        For normal queries where no immediate human intervention is needed,
        the graph routes to the resolver to attempt an automated answer.
        """
        state = _state(requires_human=False)
        assert _route_after_triage(state) == "resolver"

    def test_defaults_to_resolver_when_field_missing(self):
        """
        If requires_human is not in the state (e.g. first message with no triage
        run yet), the router must default to resolver rather than escalating.
        """
        state = _state()
        del state["requires_human"]
        assert _route_after_triage(state) == "resolver"


# ---------------------------------------------------------------------------
# _route_after_resolver
# ---------------------------------------------------------------------------

class TestRouteAfterResolver:
    def test_routes_to_escalation_when_low_confidence(self):
        """
        When the resolver's confidence is below the configured threshold
        (default 0.7), the graph escalates so a human can handle the query.
        """
        state = _state(confidence=0.5)
        with patch("app.graph.graph.settings") as mock_settings:
            mock_settings.resolver_confidence_threshold = 0.7
            assert _route_after_resolver(state) == "escalation"

    def test_routes_to_finalize_when_high_confidence(self):
        """
        When confidence meets or exceeds the threshold, the resolver's answer
        is trusted and the graph moves to finalize to return it to the user.
        """
        state = _state(confidence=0.9)
        with patch("app.graph.graph.settings") as mock_settings:
            mock_settings.resolver_confidence_threshold = 0.7
            assert _route_after_resolver(state) == "finalize"

    def test_routes_to_escalation_at_exact_threshold_boundary(self):
        """
        A confidence exactly equal to the threshold should pass (>=),
        routing to finalize rather than escalation.
        """
        state = _state(confidence=0.7)
        with patch("app.graph.graph.settings") as mock_settings:
            mock_settings.resolver_confidence_threshold = 0.7
            assert _route_after_resolver(state) == "finalize"

    def test_defaults_to_escalation_when_confidence_zero(self):
        """
        confidence=0.0 happens when the LLM call fails in run_resolver().
        This must always escalate so the customer is not left with an error.
        """
        state = _state(confidence=0.0)
        with patch("app.graph.graph.settings") as mock_settings:
            mock_settings.resolver_confidence_threshold = 0.7
            assert _route_after_resolver(state) == "escalation"


# ---------------------------------------------------------------------------
# _finalize
# ---------------------------------------------------------------------------

class TestFinalize:
    def test_copies_answer_to_final_response(self):
        """
        _finalize() must copy the resolver's answer into final_response so
        the API layer has a single consistent field to return to the user.
        """
        state = _state(answer="Your order ships in 5–7 days.")
        result = _finalize(state)
        assert result["final_response"] == "Your order ships in 5–7 days."

    def test_sets_escalated_false(self):
        """The finalize node means the resolver handled it — escalated must be False."""
        state = _state(answer="Some answer.")
        result = _finalize(state)
        assert result["escalated"] is False

    def test_clears_handoff_fields(self):
        """handoff_summary and slack_ts must be cleared so downstream code
        does not mistake a finalised response for an escalated one."""
        state = _state(answer="Answer.", handoff_summary="some old summary", slack_ts="T999")
        result = _finalize(state)
        assert result["handoff_summary"] == ""
        assert result["slack_ts"] is None

    def test_fallback_when_answer_missing(self):
        """
        If the answer field is empty or missing (edge case where resolver
        returned nothing), _finalize() must use the hardcoded fallback string
        rather than returning an empty response to the customer.
        """
        state = _state(answer="")
        result = _finalize(state)
        assert len(result["final_response"]) > 0

    def test_preserves_other_state_fields(self):
        """_finalize() must not drop any state fields it does not own."""
        state = _state(session_id="abc", intent="shipping_inquiry", confidence=0.9)
        result = _finalize(state)
        assert result["session_id"] == "abc"
        assert result["intent"] == "shipping_inquiry"
        assert result["confidence"] == pytest.approx(0.9)

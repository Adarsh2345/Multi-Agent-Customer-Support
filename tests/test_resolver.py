"""
Tests for app/agents/resolver.py

Covers:
- _format_chunks() with empty input returns the fallback string
- _format_chunks() with real chunks produces correctly formatted output
- _build_prompt() includes the customer question and intent
- _build_prompt() includes conversation history when present
- _build_prompt() omits the history block when history is empty
- run_resolver() returns correct state fields on a successful LLM call
- run_resolver() handles LLM failure gracefully (confidence=0, fallback answer)
- run_resolver() handles Qdrant retrieval failure gracefully (empty chunks)
- JSON fence stripping handles ```json ... ``` responses from Gemini
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from app.agents.resolver import _format_chunks, _build_prompt, run_resolver


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_doc(content: str, source: str = "shipping_guide.pdf") -> MagicMock:
    doc = MagicMock()
    doc.page_content = content
    doc.metadata = {"source": source}
    return doc


def _base_state(**overrides) -> dict:
    state = {
        "session_id": "test-session-1",
        "user_message": "How long does shipping take?",
        "history": [],
        "intent": "shipping_inquiry",
        "urgency": "low",
        "sentiment": "neutral",
        "requires_human": False,
    }
    state.update(overrides)
    return state


# ---------------------------------------------------------------------------
# _format_chunks
# ---------------------------------------------------------------------------

class TestFormatChunks:
    def test_empty_list_returns_fallback(self):
        """
        When no chunks are retrieved (empty list), the resolver must return
        the sentinel string so the LLM knows there is no context to draw from.
        """
        result = _format_chunks([])
        assert result == "No relevant knowledge base articles found."

    def test_single_chunk_contains_content(self):
        """
        A single chunk should produce output containing the document content,
        the source name, and the similarity score formatted to 3 decimal places.
        """
        doc = _make_doc("Standard shipping takes 5–7 business days.", "shipping_guide.pdf")
        result = _format_chunks([(doc, 0.923)])
        assert "Standard shipping takes 5–7 business days." in result
        assert "shipping_guide.pdf" in result
        assert "0.923" in result

    def test_multiple_chunks_separated_by_divider(self):
        """
        Multiple chunks should be joined by '---' dividers so the LLM can
        clearly distinguish where one excerpt ends and another begins.
        """
        doc1 = _make_doc("Chunk one content.", "file1.pdf")
        doc2 = _make_doc("Chunk two content.", "file2.pdf")
        result = _format_chunks([(doc1, 0.9), (doc2, 0.8)])
        assert "---" in result
        assert "Chunk one content." in result
        assert "Chunk two content." in result

    def test_chunk_numbered_from_one(self):
        """Excerpts should be labelled starting from [Excerpt 1 ...]."""
        doc = _make_doc("Some content.")
        result = _format_chunks([(doc, 0.85)])
        assert "Excerpt 1" in result

    def test_missing_source_metadata_uses_unknown(self):
        """
        If a document has no 'source' key in metadata, the formatter should
        fall back to 'unknown' rather than raising a KeyError.
        """
        doc = MagicMock()
        doc.page_content = "Content without source."
        doc.metadata = {}
        result = _format_chunks([(doc, 0.75)])
        assert "unknown" in result


# ---------------------------------------------------------------------------
# _build_prompt
# ---------------------------------------------------------------------------

class TestBuildPrompt:
    def test_contains_user_message(self):
        """The prompt must include the customer's exact question."""
        state = _base_state(user_message="What is your return policy?")
        result = _build_prompt(state, "Some context.")
        assert "What is your return policy?" in result

    def test_contains_intent(self):
        """The detected intent from triage must appear in the prompt."""
        state = _base_state(intent="return_request")
        result = _build_prompt(state, "context")
        assert "return_request" in result

    def test_contains_context(self):
        """The KB context string must be embedded in the prompt."""
        state = _base_state()
        result = _build_prompt(state, "Items must be returned within 30 days.")
        assert "Items must be returned within 30 days." in result

    def test_history_included_when_present(self):
        """
        When the state contains conversation history, the last few turns
        should appear in the prompt so the LLM has conversational context.
        """
        state = _base_state(history=[
            {"role": "user", "content": "Hi there"},
            {"role": "assistant", "content": "Hello! How can I help?"},
        ])
        result = _build_prompt(state, "context")
        assert "Hi there" in result
        assert "Hello! How can I help?" in result

    def test_no_history_block_when_empty(self):
        """When history is empty, the 'Recent conversation' block must not appear."""
        state = _base_state(history=[])
        result = _build_prompt(state, "context")
        assert "Recent conversation" not in result


# ---------------------------------------------------------------------------
# run_resolver (integration — all external calls mocked)
# ---------------------------------------------------------------------------

class TestRunResolver:
    def _llm_response(self, answer="Standard shipping takes 5–7 days.", confidence=0.92):
        response = MagicMock()
        response.content = json.dumps({
            "answer": answer,
            "confidence": confidence,
            "sources_used": ["shipping_guide.pdf"],
            "escalation_reason": "",
        })
        return response

    def test_successful_call_sets_answer_and_confidence(self):
        """
        When retrieval and the LLM both succeed, run_resolver() must return
        a state dict containing 'answer' and 'confidence' from the LLM response.
        """
        doc = _make_doc("Standard shipping takes 5–7 days.")
        with patch("app.agents.resolver.retrieve", return_value=[(doc, 0.91)]), \
             patch("app.agents.resolver.gemini_wait"), \
             patch("app.agents.resolver.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = self._llm_response()
            result = run_resolver(_base_state())

        assert result["answer"] == "Standard shipping takes 5–7 days."
        assert result["confidence"] == pytest.approx(0.92)

    def test_retrieval_failure_returns_empty_chunks(self):
        """
        If Qdrant raises an exception, run_resolver() must catch it, log it,
        and continue with an empty chunk list rather than propagating the error.
        The LLM is still called (with the no-context fallback string).
        """
        with patch("app.agents.resolver.retrieve", side_effect=Exception("Qdrant down")), \
             patch("app.agents.resolver.gemini_wait"), \
             patch("app.agents.resolver.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = self._llm_response(confidence=0.5)
            result = run_resolver(_base_state())

        assert result["retrieved_chunks"] == []
        assert "answer" in result

    def test_llm_failure_returns_fallback_answer(self):
        """
        If the LLM call raises an exception, run_resolver() must return a
        safe fallback answer and set confidence=0.0 so the graph routes to
        escalation rather than surfacing an error to the customer.
        """
        doc = _make_doc("Some content.")
        with patch("app.agents.resolver.retrieve", return_value=[(doc, 0.9)]), \
             patch("app.agents.resolver.gemini_wait"), \
             patch("app.agents.resolver.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.side_effect = Exception("API error")
            result = run_resolver(_base_state())

        assert result["confidence"] == 0.0
        assert "team member" in result["answer"].lower() or "trouble" in result["answer"].lower()

    def test_state_fields_are_preserved(self):
        """
        run_resolver() must return all original state fields unchanged
        alongside the new resolver-specific fields it adds.
        """
        doc = _make_doc("Content.")
        with patch("app.agents.resolver.retrieve", return_value=[(doc, 0.9)]), \
             patch("app.agents.resolver.gemini_wait"), \
             patch("app.agents.resolver.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = self._llm_response()
            result = run_resolver(_base_state(session_id="abc-123", intent="shipping_inquiry"))

        assert result["session_id"] == "abc-123"
        assert result["intent"] == "shipping_inquiry"

    def test_markdown_fenced_json_is_parsed(self):
        """
        Gemini sometimes wraps its JSON response in ```json ... ``` markdown fences.
        The fence-stripping logic in _call_gemini() must handle this so the response
        is still correctly parsed rather than raising a JSONDecodeError.
        """
        fenced_response = MagicMock()
        fenced_response.content = '```json\n{"answer": "5–7 days.", "confidence": 0.88, "sources_used": [], "escalation_reason": ""}\n```'

        doc = _make_doc("Content.")
        with patch("app.agents.resolver.retrieve", return_value=[(doc, 0.9)]), \
             patch("app.agents.resolver.gemini_wait"), \
             patch("app.agents.resolver.ChatGoogleGenerativeAI") as MockLLM:
            MockLLM.return_value.invoke.return_value = fenced_response
            result = run_resolver(_base_state())

        assert result["answer"] == "5–7 days."
        assert result["confidence"] == pytest.approx(0.88)

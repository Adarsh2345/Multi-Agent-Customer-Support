"""
Tests for app/utils/rate_limiter.py

Covers:
- gemini_wait() enforces minimum spacing between calls
- RateLimitedGemini proxies attributes to the underlying LLM
- RateLimitedGemini.invoke() calls gemini_wait() before delegating
- RateLimitedGemini.batch() calls gemini_wait() once per item
- RateLimitedGemini.generate_prompt() calls gemini_wait() before delegating
"""

from __future__ import annotations

import time
from unittest.mock import MagicMock, patch, call

import pytest

# Reset module-level state between tests so timing checks are independent
import app.utils.rate_limiter as rl_module


@pytest.fixture(autouse=True)
def reset_last_call_time():
    """Reset the module-level _last_call_time before every test."""
    rl_module._last_call_time = 0.0
    yield
    rl_module._last_call_time = 0.0


# ---------------------------------------------------------------------------
# gemini_wait
# ---------------------------------------------------------------------------

class TestGeminiWait:
    def test_first_call_does_not_wait(self):
        """
        The very first call (last_call_time=0) should return almost immediately
        because the elapsed time since epoch is far larger than _MIN_INTERVAL.
        We allow up to 0.5 s for the function itself to run.
        """
        start = time.monotonic()
        rl_module.gemini_wait()
        elapsed = time.monotonic() - start
        assert elapsed < 0.5

    def test_rapid_second_call_is_throttled(self):
        """
        Two back-to-back calls should take at least _MIN_INTERVAL seconds in total
        because the second call blocks until the interval has elapsed.
        """
        rl_module.gemini_wait()          # first call, sets _last_call_time
        start = time.monotonic()
        rl_module.gemini_wait()          # second call — must wait
        elapsed = time.monotonic() - start
        assert elapsed >= rl_module._MIN_INTERVAL - 0.1  # 0.1 s tolerance

    def test_updates_last_call_time(self):
        """
        After gemini_wait() returns, _last_call_time should be a recent
        monotonic timestamp (within the last second).
        """
        before = time.monotonic()
        rl_module.gemini_wait()
        after = time.monotonic()
        assert before <= rl_module._last_call_time <= after


# ---------------------------------------------------------------------------
# RateLimitedGemini
# ---------------------------------------------------------------------------

class TestRateLimitedGemini:
    def _make_wrapper(self):
        mock_llm = MagicMock()
        mock_llm.model_name = "gemini-2.0-flash"
        wrapper = rl_module.RateLimitedGemini(mock_llm)
        return wrapper, mock_llm

    def test_proxies_attribute_access(self):
        """
        Accessing an attribute that isn't explicitly defined on RateLimitedGemini
        (e.g. model_name) should be transparently forwarded to the underlying LLM.
        """
        wrapper, mock_llm = self._make_wrapper()
        assert wrapper.model_name == "gemini-2.0-flash"

    def test_invoke_calls_gemini_wait_then_llm(self):
        """
        invoke() must call gemini_wait() exactly once before delegating
        to the underlying LLM's invoke(). The order matters — throttle first,
        then call.
        """
        wrapper, mock_llm = self._make_wrapper()
        mock_llm.invoke.return_value = "response"

        call_order = []
        with patch.object(rl_module, "gemini_wait", side_effect=lambda: call_order.append("wait")):
            mock_llm.invoke.side_effect = lambda *a, **kw: call_order.append("invoke") or "response"
            wrapper.invoke("prompt")

        assert call_order == ["wait", "invoke"]

    def test_invoke_returns_llm_result(self):
        """invoke() should return whatever the underlying LLM returns."""
        wrapper, mock_llm = self._make_wrapper()
        mock_llm.invoke.return_value = "the answer"

        with patch.object(rl_module, "gemini_wait"):
            result = wrapper.invoke("prompt")

        assert result == "the answer"

    def test_batch_calls_gemini_wait_per_item(self):
        """
        batch() iterates over inputs and calls gemini_wait() once per item,
        not once for the whole batch. This prevents bursting all items at once.
        """
        wrapper, mock_llm = self._make_wrapper()
        mock_llm.invoke.return_value = "ok"

        with patch.object(rl_module, "gemini_wait") as mock_wait:
            wrapper.batch(["a", "b", "c"])

        assert mock_wait.call_count == 3

    def test_batch_returns_list_of_results(self):
        """batch() should return a list with one result per input item."""
        wrapper, mock_llm = self._make_wrapper()
        mock_llm.invoke.return_value = "result"

        with patch.object(rl_module, "gemini_wait"):
            results = wrapper.batch(["x", "y"])

        assert results == ["result", "result"]

    def test_generate_prompt_calls_gemini_wait(self):
        """
        generate_prompt() is called by LangChain/RAGAS internally.
        It must also go through gemini_wait() before calling the underlying LLM.
        """
        wrapper, mock_llm = self._make_wrapper()
        mock_llm.generate_prompt.return_value = "prompt_result"

        with patch.object(rl_module, "gemini_wait") as mock_wait:
            wrapper.generate_prompt("messages")

        mock_wait.assert_called_once()
        mock_llm.generate_prompt.assert_called_once_with("messages")

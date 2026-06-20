"""Simple token-bucket rate limiter for Gemini API (15 RPM free tier)."""

from __future__ import annotations

import time
import threading
from typing import Any, Iterator, AsyncIterator

_lock = threading.Lock()
_last_call_time: float = 0.0
_MIN_INTERVAL = 4.1  # seconds between calls → stays under 15 RPM


def gemini_wait() -> None:
    """Block until it is safe to make the next Gemini API call."""
    global _last_call_time
    with _lock:
        now = time.monotonic()
        wait = _MIN_INTERVAL - (now - _last_call_time)
        if wait > 0:
            time.sleep(wait)
        _last_call_time = time.monotonic()


class RateLimitedGemini:
    """
    Wraps ChatGoogleGenerativeAI so every .invoke() / .stream() / .batch()
    call goes through gemini_wait() first.  RAGAS uses .invoke() and
    .generate_prompt() — both are covered via __getattr__ interception.
    """

    def __init__(self, llm: Any) -> None:
        object.__setattr__(self, "_llm", llm)

    # Proxy attribute access to the underlying LLM so RAGAS can inspect
    # metadata fields (e.g. model_name, _llm_type) without issues.
    def __getattr__(self, name: str) -> Any:
        return getattr(object.__getattribute__(self, "_llm"), name)

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        gemini_wait()
        return object.__getattribute__(self, "_llm").invoke(*args, **kwargs)

    def stream(self, *args: Any, **kwargs: Any) -> Iterator:
        gemini_wait()
        return object.__getattribute__(self, "_llm").stream(*args, **kwargs)

    def batch(self, inputs: list, *args: Any, **kwargs: Any) -> list:
        results = []
        for inp in inputs:
            gemini_wait()
            results.append(object.__getattribute__(self, "_llm").invoke(inp, *args, **kwargs))
        return results

    # LangChain / RAGAS sometimes calls generate_prompt directly
    def generate_prompt(self, *args: Any, **kwargs: Any) -> Any:
        gemini_wait()
        return object.__getattribute__(self, "_llm").generate_prompt(*args, **kwargs)

    async def ainvoke(self, *args: Any, **kwargs: Any) -> Any:
        gemini_wait()
        return await object.__getattribute__(self, "_llm").ainvoke(*args, **kwargs)

    async def agenerate_prompt(self, *args: Any, **kwargs: Any) -> Any:
        gemini_wait()
        return await object.__getattribute__(self, "_llm").agenerate_prompt(*args, **kwargs)

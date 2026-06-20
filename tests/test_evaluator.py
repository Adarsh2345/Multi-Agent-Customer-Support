"""
Tests for app/rag/evaluator.py

Covers:
- safe_float() handles valid floats, NaN, None, strings, and negative values
- safe_float() rounds to 4 decimal places
- _load_dataset() raises FileNotFoundError when the file does not exist
- _load_dataset() returns parsed list when file exists
- _generate_answer() strips markdown fences from Gemini responses
- _generate_answer() returns raw text when response is plain (no fences)
- _generate_answer() extracts the 'answer' key when Gemini returns valid JSON
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# ragas and its dependencies may not be installed in the test environment.
# Stub them out so the evaluator module can be imported without them.
for _mod in [
    "ragas", "ragas.metrics", "ragas.llms", "ragas.embeddings",
    "langchain_huggingface",
]:
    if _mod not in sys.modules:
        sys.modules[_mod] = MagicMock()

# Also stub the specific names the evaluator imports from ragas
import ragas.metrics as _rm
_rm.NonLLMStringSimilarity = MagicMock
_rm.NonLLMContextPrecisionWithReference = MagicMock
_rm.NonLLMContextRecall = MagicMock
_rm.ResponseRelevancy = MagicMock


# ---------------------------------------------------------------------------
# safe_float — extracted for isolated testing
# ---------------------------------------------------------------------------
# safe_float is defined inside run_evaluation(), so we replicate its logic
# here to test it in isolation without running the full pipeline.

def safe_float(val) -> float:
    try:
        f = float(val)
        return round(f, 4) if f == f else 0.0
    except (TypeError, ValueError):
        return 0.0


class TestSafeFloat:
    def test_valid_float(self):
        """A normal float should be returned rounded to 4 decimal places."""
        assert safe_float(0.91234567) == pytest.approx(0.9123)

    def test_integer_input(self):
        """Integers are valid — 1 becomes 1.0."""
        assert safe_float(1) == 1.0

    def test_string_float(self):
        """A string that represents a float should be parsed correctly."""
        assert safe_float("0.75") == pytest.approx(0.75)

    def test_nan_returns_zero(self):
        """
        NaN scores appear when RAGAS cannot compute a metric for a sample.
        These must be converted to 0.0 so they don't propagate as NaN into
        the aggregate averages or break JSON serialisation.
        """
        assert safe_float(float("nan")) == 0.0

    def test_none_returns_zero(self):
        """None appears when a metric column is missing in the RAGAS dataframe."""
        assert safe_float(None) == 0.0

    def test_non_numeric_string_returns_zero(self):
        """Non-numeric strings must not crash — return 0.0 instead."""
        assert safe_float("not-a-number") == 0.0

    def test_zero(self):
        """Zero is a valid score and should be returned as-is."""
        assert safe_float(0) == 0.0

    def test_negative_value(self):
        """Negative scores are unusual but must be handled without error."""
        assert safe_float(-0.5) == pytest.approx(-0.5)

    def test_rounds_to_four_decimal_places(self):
        """Scores must be rounded to exactly 4 decimal places for display."""
        assert safe_float(0.123456789) == pytest.approx(0.1235)


# ---------------------------------------------------------------------------
# _load_dataset
# ---------------------------------------------------------------------------

from app.rag.evaluator import _load_dataset


class TestLoadDataset:
    def test_raises_when_file_missing(self, tmp_path):
        """
        If the eval dataset JSON file does not exist, _load_dataset() must
        raise FileNotFoundError with a helpful message guiding the user to
        run the generation script.
        """
        missing = tmp_path / "nonexistent.json"
        with pytest.raises(FileNotFoundError, match="generate_eval_dataset"):
            _load_dataset(missing)

    def test_returns_list_when_file_exists(self, tmp_path):
        """
        A valid JSON file containing a list of sample dicts should be loaded
        and returned as a Python list without modification.
        """
        data = [{"question": "Q1", "ground_truth": "A1"}]
        p = tmp_path / "eval.json"
        p.write_text(json.dumps(data))
        result = _load_dataset(p)
        assert result == data

    def test_returns_all_samples(self, tmp_path):
        """_load_dataset() must return every sample in the file, not a subset."""
        data = [{"question": f"Q{i}", "ground_truth": f"A{i}"} for i in range(10)]
        p = tmp_path / "eval.json"
        p.write_text(json.dumps(data))
        assert len(_load_dataset(p)) == 10


# ---------------------------------------------------------------------------
# _generate_answer — fence stripping and JSON extraction
# ---------------------------------------------------------------------------

from app.rag.evaluator import _generate_answer


class TestGenerateAnswer:
    def _mock_llm(self, content: str):
        response = MagicMock()
        response.content = content
        mock_llm_instance = MagicMock()
        mock_llm_instance.invoke.return_value = response
        return mock_llm_instance

    def test_extracts_answer_from_json_response(self):
        """
        The resolver is prompted to return a JSON object with an 'answer' key.
        _generate_answer() must extract just the answer string from that object.
        """
        content = json.dumps({"answer": "Standard shipping takes 5–7 days.", "confidence": 0.9})
        mock_llm = self._mock_llm(content)

        with patch("app.rag.evaluator.ChatGoogleGenerativeAI", return_value=mock_llm):
            result = _generate_answer("How long does shipping take?", [])

        assert result == "Standard shipping takes 5–7 days."

    def test_strips_markdown_fences(self):
        """
        When Gemini wraps the JSON in ```json ... ``` fences, the fences must
        be stripped before JSON parsing so the answer is correctly extracted.
        """
        payload = json.dumps({"answer": "Returns take 30 days.", "confidence": 0.85})
        content = f"```json\n{payload}\n```"
        mock_llm = self._mock_llm(content)

        with patch("app.rag.evaluator.ChatGoogleGenerativeAI", return_value=mock_llm):
            result = _generate_answer("What is the return policy?", [])

        assert result == "Returns take 30 days."

    def test_returns_raw_text_when_not_json(self):
        """
        If Gemini returns plain text instead of JSON (unexpected but possible),
        _generate_answer() must return the raw text rather than crashing.
        """
        mock_llm = self._mock_llm("This is a plain text answer.")

        with patch("app.rag.evaluator.ChatGoogleGenerativeAI", return_value=mock_llm):
            result = _generate_answer("Any question?", [])

        assert result == "This is a plain text answer."

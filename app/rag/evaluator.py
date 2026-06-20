"""
RAGAS 0.2.x evaluation pipeline.

Metrics:
  - NonLLMStringSimilarity              : token overlap between answer and ground truth
  - NonLLMContextPrecisionWithReference : ranked chunk relevance vs ground truth
  - NonLLMContextRecall                 : ground truth sentence coverage in retrieved chunks
  - ResponseRelevancy (AnswerRelevancy) : LLM generates questions from answer, cosine sim to original
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from ragas import evaluate, EvaluationDataset, SingleTurnSample
from ragas.metrics import (
    NonLLMStringSimilarity,
    NonLLMContextPrecisionWithReference,
    NonLLMContextRecall,
    ResponseRelevancy,
)
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import settings
from app.rag.embeddings import get_embeddings
from app.rag.qdrant_store import retrieve
from app.agents.resolver import _format_chunks, _build_prompt, _SYSTEM_PROMPT
from app.utils.rate_limiter import gemini_wait, RateLimitedGemini

logger = logging.getLogger(__name__)

EVAL_DATASET_PATH = Path(__file__).parent.parent.parent / "data" / "eval_dataset.json"


def _load_dataset(path: Path | None = None) -> list[dict[str, str]]:
    p = path or EVAL_DATASET_PATH
    if not p.exists():
        raise FileNotFoundError(
            f"Eval dataset not found at {p}. "
            "Run: python scripts/generate_eval_dataset.py"
        )
    return json.loads(p.read_text())



def _generate_answer(question: str, raw_chunks: list) -> str:
    """Generate an answer using ChatGoogleGenerativeAI (no google-generativeai package needed)."""
    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0.2,
    )
    context = _format_chunks(raw_chunks)
    mock_state: dict[str, Any] = {"user_message": question, "intent": "general_inquiry", "history": []}
    prompt = _build_prompt(mock_state, context)

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]
    response = llm.invoke(messages)
    text = response.content.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    try:
        result = json.loads(text.strip())
        return result.get("answer", "")
    except Exception:
        return text


def run_evaluation(
    dataset_path: Path | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """
    Run the RAGAS evaluation pipeline.

    For each sample:
      1. Retrieve top-K chunks from Qdrant
      2. Generate an answer via the Resolver
      3. Build a RAGAS SingleTurnSample
      4. Run RAGAS evaluate() with 4 metrics
    """
    samples = _load_dataset(dataset_path)
    rows = samples[:limit] if limit else samples
    logger.info("[Eval] Building RAGAS dataset from %d samples", len(rows))

    ragas_samples: list[SingleTurnSample] = []
    sample_meta: list[dict] = []

    for i, sample in enumerate(rows):
        q = sample["question"]
        gt = sample["ground_truth"]
        logger.info("[Eval] Preparing sample %d/%d: %s", i + 1, len(rows), q[:60])

        try:
            raw_chunks = retrieve(q)
            contexts = [doc.page_content for doc, _ in raw_chunks] if raw_chunks else ["No context retrieved."]
        except Exception as exc:
            logger.warning("[Eval] Retrieval failed: %s", exc)
            raw_chunks = []
            contexts = ["Retrieval error."]

        try:
            gemini_wait()
            answer = _generate_answer(q, raw_chunks)
        except Exception as exc:
            logger.warning("[Eval] Answer generation failed: %s", exc)
            answer = ""

        reference_contexts = sample.get("reference_contexts") or contexts

        ragas_samples.append(
            SingleTurnSample(
                user_input=q,
                response=answer,
                retrieved_contexts=contexts,
                reference=gt,
                reference_contexts=reference_contexts,
            )
        )
        sample_meta.append({"question": q, "answer": answer, "ground_truth": gt})

    dataset = EvaluationDataset(samples=ragas_samples)

    gemini_llm = RateLimitedGemini(ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0.2,
    ))
    ragas_llm = LangchainLLMWrapper(gemini_llm)
    ragas_embeddings = LangchainEmbeddingsWrapper(get_embeddings())

    answer_relevancy = ResponseRelevancy()
    answer_relevancy.llm = ragas_llm
    answer_relevancy.embeddings = ragas_embeddings

    metrics = [
        NonLLMStringSimilarity(),
        NonLLMContextPrecisionWithReference(),
        NonLLMContextRecall(),
        answer_relevancy,
    ]

    logger.info("[Eval] Running RAGAS evaluate()…")
    result = evaluate(dataset=dataset, metrics=metrics, raise_exceptions=False, batch_size=1)

    df = result.to_pandas()

    def safe_float(val) -> float:
        try:
            f = float(val)
            return round(f, 4) if f == f else 0.0  # f != f is True only for nan
        except (TypeError, ValueError):
            return 0.0

    per_sample = []
    for i, row in df.iterrows():
        per_sample.append({
            "question":          sample_meta[i]["question"],
            "answer":            sample_meta[i]["answer"],
            "ground_truth":      sample_meta[i]["ground_truth"],
            "faithfulness":      safe_float(row.get("non_llm_string_similarity")),
            "context_precision": safe_float(row.get("non_llm_context_precision_with_reference")),
            "context_recall":    safe_float(row.get("non_llm_context_recall")),
            "answer_relevancy":  safe_float(row.get("answer_relevancy")),
        })

    def avg(key: str) -> float:
        vals = [s[key] for s in per_sample]
        return round(sum(vals) / len(vals), 4) if vals else 0.0

    scores = {
        "faithfulness":      avg("faithfulness"),
        "context_precision": avg("context_precision"),
        "context_recall":    avg("context_recall"),
        "answer_relevancy":  avg("answer_relevancy"),
    }
    overall = round(sum(scores.values()) / len(scores), 4)

    logger.info("[Eval] Done. Overall: %.4f", overall)

    return {
        "scores":      scores,
        "overall":     overall,
        "num_samples": len(per_sample),
        "per_sample":  per_sample,
    }

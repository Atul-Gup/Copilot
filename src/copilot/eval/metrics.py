from copilot.eval.types import EvalResult
from copilot.retrieval.chunk_store import RetrievedChunk


def retrieval_hit(chunks: list[RetrievedChunk], expected_doc_ids: list[str]) -> bool:
    if not expected_doc_ids:
        return False
    retrieved_doc_ids = {c.doc_id for c in chunks}
    return bool(retrieved_doc_ids & set(expected_doc_ids))


def _parse_judge_verdicts(payload: dict, num_items: int) -> list[bool]:
    """Fails closed: any missing or malformed judge entry defaults to incorrect."""
    by_index: dict[int, bool] = {}
    for entry in payload.get("verdicts", []):
        try:
            idx = int(entry["index"])
            by_index[idx] = bool(entry["correct"])
        except (KeyError, TypeError, ValueError):
            continue
    return [by_index.get(i, False) for i in range(num_items)]


def _rate(numerator_items: list, predicate) -> float | None:
    if not numerator_items:
        return None
    return sum(1 for item in numerator_items if predicate(item)) / len(numerator_items)


def _metrics_for(subset: list[EvalResult]) -> dict:
    answerable = [r for r in subset if not r.no_answer_expected]
    no_answer_subset = [r for r in subset if r.no_answer_expected]
    judged = [r for r in answerable if r.answer_correct is not None]

    avg_confidence = sum(r.confidence for r in subset) / len(subset) if subset else None
    citation_rate = (
        sum(r.citation_support_rate for r in answerable) / len(answerable) if answerable else None
    )

    return {
        "n": len(subset),
        "retrieval_hit_rate": _rate(answerable, lambda r: r.retrieval_hit),
        "answer_correctness_rate": _rate(judged, lambda r: r.answer_correct),
        "citation_support_rate": citation_rate,
        "correct_refusal_rate": _rate(no_answer_subset, lambda r: r.no_answer_actual),
        "false_refusal_rate": _rate(answerable, lambda r: r.no_answer_actual),
        "avg_confidence": avg_confidence,
    }


def compute_aggregate_metrics(results: list[EvalResult]) -> dict:
    by_category = {
        category: _metrics_for([r for r in results if r.category == category])
        for category in sorted({r.category for r in results})
    }
    return {"overall": _metrics_for(results), "by_category": by_category}

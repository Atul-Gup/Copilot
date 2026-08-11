from datetime import datetime, timezone

from copilot.eval.golden_set import GoldenQuestion
from copilot.eval.types import EvalResult

_STRATEGY_LABELS = {
    "dense": "Dense only",
    "sparse": "Sparse (BM25) only",
    "hybrid_no_rerank": "Hybrid (RRF, no rerank)",
    "hybrid_rerank": "Hybrid (RRF + LLM rerank)",
}


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _headline(retrieval_comparison: dict) -> str:
    dense = retrieval_comparison.get("dense", {}).get("overall")
    hybrid = retrieval_comparison.get("hybrid_rerank", {}).get("overall")
    if dense is None or hybrid is None:
        return "_Not enough data to compute a headline comparison._"
    delta = (hybrid - dense) * 100
    return (
        f"Hybrid retrieval (RRF + rerank) achieved a **{_pct(hybrid)}** correct-source "
        f"retrieval rate, vs **{_pct(dense)}** for dense-only retrieval — "
        f"a **{delta:+.1f} point** change."
    )


def _retrieval_comparison_table(retrieval_comparison: dict) -> str:
    strategies = list(retrieval_comparison.keys())
    lines = ["| Strategy | Hit rate |", "|---|---|"]
    for name in strategies:
        lines.append(f"| {_STRATEGY_LABELS.get(name, name)} | {_pct(retrieval_comparison[name]['overall'])} |")

    categories = sorted({c for s in retrieval_comparison.values() for c in s["by_category"]})
    lines.append("")
    lines.append("### By category")
    lines.append("")
    header = "| Category | " + " | ".join(_STRATEGY_LABELS.get(s, s) for s in strategies) + " |"
    lines.append(header)
    lines.append("|" + "---|" * (len(strategies) + 1))
    for category in categories:
        row = [category] + [_pct(retrieval_comparison[s]["by_category"].get(category)) for s in strategies]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _metrics_table(metrics: dict) -> str:
    m = metrics
    lines = [
        "| Metric | Value |",
        "|---|---|",
        f"| N | {m['n']} |",
        f"| Retrieval hit rate | {_pct(m['retrieval_hit_rate'])} |",
        f"| Answer correctness rate | {_pct(m['answer_correctness_rate'])} |",
        f"| Citation support rate | {_pct(m['citation_support_rate'])} |",
        f"| Correct refusal rate | {_pct(m['correct_refusal_rate'])} |",
        f"| False refusal rate | {_pct(m['false_refusal_rate'])} |",
        f"| Avg confidence | {m['avg_confidence']:.3f} |" if m["avg_confidence"] is not None else "| Avg confidence | n/a |",
    ]
    return "\n".join(lines)


def _by_category_metrics_table(by_category: dict) -> str:
    lines = [
        "| Category | N | Hit rate | Correctness | Citation support | Correct refusal | False refusal | Avg confidence |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for category, m in sorted(by_category.items()):
        avg_conf = f"{m['avg_confidence']:.3f}" if m["avg_confidence"] is not None else "n/a"
        lines.append(
            f"| {category} | {m['n']} | {_pct(m['retrieval_hit_rate'])} | {_pct(m['answer_correctness_rate'])} "
            f"| {_pct(m['citation_support_rate'])} | {_pct(m['correct_refusal_rate'])} | {_pct(m['false_refusal_rate'])} | {avg_conf} |"
        )
    return "\n".join(lines)


def _detail_table(results: list[EvalResult], golden_set: list[GoldenQuestion]) -> str:
    questions_by_id = {gq.id: gq for gq in golden_set}
    lines = [
        "| ID | Category | Question | Retrieval Hit | Answer Correct | Citation Support | No-Answer (exp/actual) | Confidence |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        gq = questions_by_id.get(r.question_id)
        question_text = gq.question if gq else "?"
        correct = "n/a" if r.answer_correct is None else ("Yes" if r.answer_correct else "No")
        lines.append(
            f"| {r.question_id} | {r.category} | {question_text} | {'Yes' if r.retrieval_hit else 'No'} | {correct} "
            f"| {_pct(r.citation_support_rate)} | {r.no_answer_expected}/{r.no_answer_actual} | {r.confidence:.3f} |"
        )
    return "\n".join(lines)


def render_markdown_report(
    retrieval_comparison: dict,
    results: list[EvalResult],
    aggregate_metrics: dict,
    golden_set: list[GoldenQuestion],
    strategy: str,
) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sections = [
        "# Support Knowledge Copilot — Evaluation Report",
        "",
        f"Generated: {timestamp}  ",
        f"Full-pipeline strategy: `{strategy}`  ",
        f"Golden set size: {len(golden_set)} questions",
        "",
        "## Headline",
        "",
        _headline(retrieval_comparison),
        "",
        "## Retrieval strategy comparison (no chat completions)",
        "",
        _retrieval_comparison_table(retrieval_comparison),
        "",
        f"## Full pipeline metrics (strategy=`{strategy}`)",
        "",
        _metrics_table(aggregate_metrics["overall"]),
        "",
        "### By category",
        "",
        _by_category_metrics_table(aggregate_metrics["by_category"]),
        "",
        "## Per-question detail",
        "",
        _detail_table(results, golden_set),
        "",
    ]
    return "\n".join(sections)

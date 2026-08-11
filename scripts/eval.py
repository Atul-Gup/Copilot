import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from copilot.config import settings
from copilot.eval.golden_set import load_golden_set
from copilot.eval.metrics import compute_aggregate_metrics
from copilot.eval.report import render_markdown_report
from copilot.eval.runner import run_full_pipeline_eval, run_retrieval_comparison
from copilot.retrieval.pipeline import RetrievalContext

_GOLDEN_SET_PATH = Path(__file__).resolve().parent.parent / "eval_sets" / "golden_qa.yaml"
_REPORT_PATH = Path(__file__).resolve().parent.parent / "reports" / "eval_report.md"
_RESULTS_JSON_PATH = Path(__file__).resolve().parent.parent / "reports" / "eval_results.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the evaluation suite against the golden Q&A set.")
    parser.add_argument("--strategy", choices=["hybrid", "hybrid_no_rerank"], default="hybrid")
    parser.add_argument("--limit", type=int, default=None, help="Only evaluate the first N golden questions")
    parser.add_argument("--k", type=int, default=None, help="Retrieval top-k (defaults to settings.final_k)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    golden_set = load_golden_set(_GOLDEN_SET_PATH)
    if args.limit:
        golden_set = golden_set[: args.limit]
    k = args.k or settings.final_k

    n_answerable = sum(1 for gq in golden_set if not gq.expects_no_answer)
    print(f"Golden set: {len(golden_set)} questions ({n_answerable} answerable, {len(golden_set) - n_answerable} no-answer)")
    print("Estimated OpenAI calls:")
    print(f"  Retrieval comparison: ~{n_answerable * 4} embedding calls across 4 strategies (no generation)")
    print(f"  Full pipeline ({args.strategy}): ~{len(golden_set) * 3} chat/embedding calls + 1 batched judge call")
    print("  (gpt-4o-mini + text-embedding-3-small — expect well under $1 total for this set size)\n")

    ctx = RetrievalContext(settings)

    print("Running retrieval strategy comparison...")
    retrieval_comparison = run_retrieval_comparison(ctx, golden_set, k)

    print(f"Running full pipeline eval (strategy={args.strategy})...")
    results = run_full_pipeline_eval(ctx, golden_set, args.strategy, limit=args.limit)
    aggregate_metrics = compute_aggregate_metrics(results)

    report = render_markdown_report(retrieval_comparison, results, aggregate_metrics, golden_set, args.strategy)
    _REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    _REPORT_PATH.write_text(report, encoding="utf-8")

    questions_by_id = {gq.id: gq.question for gq in golden_set}
    results_json = [{**asdict(r), "question": questions_by_id.get(r.question_id, "")} for r in results]
    payload = {
        "strategy": args.strategy,
        "golden_set_size": len(golden_set),
        "retrieval_comparison": retrieval_comparison,
        "aggregate_metrics": aggregate_metrics,
        "results": results_json,
    }
    _RESULTS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    _RESULTS_JSON_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"\nReport written to {_REPORT_PATH}")
    print(f"Structured results written to {_RESULTS_JSON_PATH}\n")
    overall = aggregate_metrics["overall"]
    print(f"Retrieval hit rate:      {overall['retrieval_hit_rate']}")
    print(f"Answer correctness:      {overall['answer_correctness_rate']}")
    print(f"Citation support rate:   {overall['citation_support_rate']}")
    print(f"Correct refusal rate:    {overall['correct_refusal_rate']}")
    print(f"False refusal rate:      {overall['false_refusal_rate']}")
    print(f"Dense-only hit rate:     {retrieval_comparison['dense']['overall']}")
    print(f"Hybrid+rerank hit rate:  {retrieval_comparison['hybrid_rerank']['overall']}")


if __name__ == "__main__":
    main()

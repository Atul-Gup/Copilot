import json

from openai import OpenAI

from copilot.eval.golden_set import GoldenQuestion
from copilot.eval.metrics import _parse_judge_verdicts, retrieval_hit
from copilot.eval.types import EvalResult
from copilot.generation.answer import answer_question
from copilot.retrieval.pipeline import RetrievalContext, dense_only_search, hybrid_search, sparse_only_search

_RETRIEVAL_STRATEGIES = {
    "dense": lambda ctx, q, k: dense_only_search(ctx, q, k=k),
    "sparse": lambda ctx, q, k: sparse_only_search(ctx, q, k=k),
    "hybrid_no_rerank": lambda ctx, q, k: hybrid_search(ctx, q, final_k=k, use_rerank=False),
    "hybrid_rerank": lambda ctx, q, k: hybrid_search(ctx, q, final_k=k, use_rerank=True),
}

_JUDGE_SYSTEM_PROMPT = (
    "You are grading whether a generated answer correctly matches the expected answer summary "
    "for a support question. Minor wording differences are fine; focus on whether the key facts "
    "match, including whether it correctly reflects which source is current when documents "
    "conflict. Respond with JSON only."
)


def _hit_rate_by_category(hits: list[tuple[str, bool]]) -> dict:
    by_category: dict[str, list[bool]] = {}
    for category, hit in hits:
        by_category.setdefault(category, []).append(hit)
    overall = [hit for _, hit in hits]
    return {
        "overall": sum(overall) / len(overall) if overall else None,
        "by_category": {
            category: sum(values) / len(values) if values else None
            for category, values in sorted(by_category.items())
        },
    }


def run_retrieval_comparison(ctx: RetrievalContext, golden_set: list[GoldenQuestion], k: int) -> dict[str, dict]:
    """Cheap, no chat completions: hit rate for each retrieval strategy, overall + by category."""
    questions = [gq for gq in golden_set if not gq.expects_no_answer]
    comparison: dict[str, dict] = {}
    for name, search_fn in _RETRIEVAL_STRATEGIES.items():
        hits = [(gq.category, retrieval_hit(search_fn(ctx, gq.question, k), gq.expected_doc_ids)) for gq in questions]
        comparison[name] = _hit_rate_by_category(hits)
    return comparison


def _build_judge_prompt(items: list[tuple[str, str, str]]) -> str:
    lines = []
    for i, (question, expected, actual) in enumerate(items):
        lines.append(f"[{i}] Question: {question}\nExpected: {expected}\nGenerated answer: {actual}")
    lines.append(
        '\nRespond with JSON: {"verdicts": [{"index": 0, "correct": true}, ...]}, '
        "one entry per numbered item above."
    )
    return "\n\n".join(lines)


_JUDGE_SUB_BATCH_SIZE = 15


def _judge_sub_batch(client: OpenAI, chat_model: str, items: list[tuple[str, str, str]]) -> list[bool]:
    response = client.chat.completions.create(
        model=chat_model,
        messages=[
            {"role": "system", "content": _JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": _build_judge_prompt(items)},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=2000,
    )
    try:
        payload = json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, TypeError):
        # Malformed/truncated judge response — fail this sub-batch closed (incorrect)
        # rather than crash the whole eval run over one judge call.
        payload = {}
    return _parse_judge_verdicts(payload, len(items))


def judge_answers_batch(client: OpenAI, chat_model: str, items: list[tuple[str, str, str]]) -> list[bool]:
    """items are (question, expected_answer_summary, generated_answer) triples. Split into
    bounded sub-batches so one long/malformed response can't take out the whole judgment set."""
    verdicts: list[bool] = []
    for i in range(0, len(items), _JUDGE_SUB_BATCH_SIZE):
        verdicts.extend(_judge_sub_batch(client, chat_model, items[i : i + _JUDGE_SUB_BATCH_SIZE]))
    return verdicts


def run_full_pipeline_eval(
    ctx: RetrievalContext,
    golden_set: list[GoldenQuestion],
    strategy: str,
    limit: int | None = None,
) -> list[EvalResult]:
    """Runs the real generation + citation-verification pipeline (Phase 4) for every question
    under the given strategy ('hybrid' or 'hybrid_no_rerank'), then one batched judge call for
    answer correctness on the non-no_answer questions."""
    use_rerank = strategy == "hybrid"
    questions = golden_set[:limit] if limit else golden_set

    answered = [(gq, answer_question(ctx, gq.question, use_rerank=use_rerank)) for gq in questions]

    judge_items = [
        (gq.question, gq.expected_answer_summary, result.answer)
        for gq, result in answered
        if not gq.expects_no_answer
    ]
    verdicts = iter(judge_answers_batch(ctx.client, ctx.settings.chat_model, judge_items))

    eval_results = []
    for gq, result in answered:
        all_citations = [c for s in result.statements for c in s.citations]
        citation_rate = (
            sum(1 for c in all_citations if c.supported) / len(all_citations) if all_citations else 0.0
        )
        eval_results.append(
            EvalResult(
                question_id=gq.id,
                category=gq.category,
                retrieval_hit=retrieval_hit(result.retrieved_chunks, gq.expected_doc_ids),
                no_answer_expected=gq.expects_no_answer,
                no_answer_actual=result.no_answer,
                confidence=result.confidence,
                confidence_breakdown=result.confidence_breakdown,
                citation_support_rate=citation_rate,
                answer_correct=None if gq.expects_no_answer else next(verdicts),
            )
        )
    return eval_results

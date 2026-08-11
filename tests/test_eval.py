from pathlib import Path
from types import SimpleNamespace

import yaml

from copilot.eval.golden_set import load_golden_set
from copilot.eval.metrics import _parse_judge_verdicts, compute_aggregate_metrics, retrieval_hit
from copilot.eval.report import render_markdown_report
from copilot.eval.runner import judge_answers_batch
from copilot.eval.types import EvalResult
from copilot.retrieval.chunk_store import RetrievedChunk


def _make_chunk(doc_id: str) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=f"{doc_id}::heading::0",
        doc_id=doc_id,
        text="text",
        heading_path="Doc > Section",
        strategy="heading",
        source_name="Doc",
        doc_type="faq",
        section="Section",
        last_updated="2025-01-01",
        access_level="public",
    )


def test_retrieval_hit_true_when_expected_doc_present():
    chunks = [_make_chunk("doc-a"), _make_chunk("doc-b")]
    assert retrieval_hit(chunks, ["doc-b", "doc-c"]) is True


def test_retrieval_hit_false_when_no_overlap():
    chunks = [_make_chunk("doc-a")]
    assert retrieval_hit(chunks, ["doc-z"]) is False


def test_retrieval_hit_false_when_no_expected_docs():
    chunks = [_make_chunk("doc-a")]
    assert retrieval_hit(chunks, []) is False


def test_parse_judge_verdicts_fails_closed():
    payload = {"verdicts": [{"index": 0, "correct": True}, {"index": 2, "correct": False}]}
    verdicts = _parse_judge_verdicts(payload, num_items=3)
    assert verdicts == [True, False, False]  # index 1 missing -> defaults False


def _result(question_id, category, hit, no_answer_expected, no_answer_actual, correct=None, citation_rate=1.0, confidence=0.8):
    return EvalResult(
        question_id=question_id,
        category=category,
        retrieval_hit=hit,
        no_answer_expected=no_answer_expected,
        no_answer_actual=no_answer_actual,
        confidence=confidence,
        confidence_breakdown={},
        citation_support_rate=citation_rate,
        answer_correct=correct,
    )


def test_compute_aggregate_metrics_basic_rates():
    results = [
        _result("q1", "simple_lookup", hit=True, no_answer_expected=False, no_answer_actual=False, correct=True),
        _result("q2", "simple_lookup", hit=False, no_answer_expected=False, no_answer_actual=False, correct=False),
        _result("q3", "no_answer", hit=False, no_answer_expected=True, no_answer_actual=True),
        _result("q4", "no_answer", hit=False, no_answer_expected=True, no_answer_actual=False),
    ]
    metrics = compute_aggregate_metrics(results)

    overall = metrics["overall"]
    assert overall["retrieval_hit_rate"] == 0.5  # only among the 2 answerable questions
    assert overall["answer_correctness_rate"] == 0.5
    assert overall["correct_refusal_rate"] == 0.5  # 1 of 2 no_answer questions correctly refused

    by_category = metrics["by_category"]
    assert by_category["simple_lookup"]["retrieval_hit_rate"] == 0.5
    assert by_category["no_answer"]["retrieval_hit_rate"] is None  # no answerable items in this category
    assert by_category["no_answer"]["correct_refusal_rate"] == 0.5


def test_compute_aggregate_metrics_false_refusal_rate():
    results = [
        _result("q1", "simple_lookup", hit=True, no_answer_expected=False, no_answer_actual=True, correct=False),
        _result("q2", "simple_lookup", hit=True, no_answer_expected=False, no_answer_actual=False, correct=True),
    ]
    metrics = compute_aggregate_metrics(results)
    assert metrics["overall"]["false_refusal_rate"] == 0.5


def test_load_golden_set_from_real_file():
    path = Path(__file__).resolve().parent.parent / "eval_sets" / "golden_qa.yaml"
    golden_set = load_golden_set(path)

    assert len(golden_set) >= 50
    categories = {gq.category for gq in golden_set}
    assert categories == {"simple_lookup", "multi_doc", "ambiguous", "outdated_trap", "no_answer"}
    no_answer_questions = [gq for gq in golden_set if gq.expects_no_answer]
    assert all(gq.expected_doc_ids == [] for gq in no_answer_questions)
    assert all(gq.expected_doc_ids for gq in golden_set if not gq.expects_no_answer)


def test_load_golden_set_parses_minimal_yaml(tmp_path):
    path = tmp_path / "mini.yaml"
    path.write_text(
        yaml.dump(
            [
                {
                    "id": "q1",
                    "category": "simple_lookup",
                    "question": "What?",
                    "expected_doc_ids": ["doc-a"],
                    "expected_answer_summary": "An answer.",
                    "expects_no_answer": False,
                }
            ]
        ),
        encoding="utf-8",
    )
    golden_set = load_golden_set(path)
    assert len(golden_set) == 1
    assert golden_set[0].id == "q1"


def test_render_markdown_report_has_expected_sections():
    retrieval_comparison = {
        "dense": {"overall": 0.7, "by_category": {"simple_lookup": 0.8}},
        "sparse": {"overall": 0.6, "by_category": {"simple_lookup": 0.6}},
        "hybrid_no_rerank": {"overall": 0.85, "by_category": {"simple_lookup": 0.9}},
        "hybrid_rerank": {"overall": 0.9, "by_category": {"simple_lookup": 0.95}},
    }
    results = [_result("q1", "simple_lookup", hit=True, no_answer_expected=False, no_answer_actual=False, correct=True)]
    aggregate_metrics = compute_aggregate_metrics(results)

    class FakeGQ:
        id = "q1"
        question = "What?"

    report = render_markdown_report(retrieval_comparison, results, aggregate_metrics, [FakeGQ()], "hybrid")

    assert "# Support Knowledge Copilot" in report
    assert "## Headline" in report
    assert "## Retrieval strategy comparison" in report
    assert "## Per-question detail" in report
    assert "90.0%" in report  # hybrid_rerank overall hit rate
    assert "q1" in report


def _fake_client(content: str):
    def create(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_judge_answers_batch_fails_closed_on_malformed_json():
    client = _fake_client('{"verdicts": [{"index": 0, "correct": tr')  # truncated JSON
    items = [("Q?", "expected", "actual")]

    verdicts = judge_answers_batch(client, "gpt-4o-mini", items)

    assert verdicts == [False]


def test_judge_answers_batch_splits_into_sub_batches():
    call_count = 0

    def create(**kwargs):
        nonlocal call_count
        call_count += 1
        # Each sub-batch call only needs to answer for the items it was given.
        content = kwargs["messages"][1]["content"]
        n_items = content.count("] Question:")
        verdicts = [{"index": i, "correct": True} for i in range(n_items)]
        import json as _json

        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=_json.dumps({"verdicts": verdicts})))]
        )

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    items = [(f"Q{i}", "expected", "actual") for i in range(20)]  # > _JUDGE_SUB_BATCH_SIZE (15)

    verdicts = judge_answers_batch(client, "gpt-4o-mini", items)

    assert verdicts == [True] * 20
    assert call_count == 2  # 15 + 5, split into two sub-batches

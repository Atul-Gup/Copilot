from types import SimpleNamespace

from copilot.generation.answer import (
    _parse_generation_response,
    generate_answer,
    render_answer_text,
    should_short_circuit_to_no_answer,
)
from copilot.generation.citation_check import _parse_verdicts, verify_citations
from copilot.generation.confidence import compute_confidence
from copilot.generation.prompts import render_chunk_list
from copilot.generation.types import CitedChunk, Statement
from copilot.retrieval.chunk_store import RetrievedChunk


def _fake_client(content: str):
    def create(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def _make_chunk(chunk_id: str, text: str = "some chunk text") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        doc_id=chunk_id.split("::")[0],
        text=text,
        heading_path="Doc > Section",
        strategy="heading",
        source_name="Some Doc",
        doc_type="faq",
        section="Section",
        last_updated="2025-01-01",
        access_level="public",
    )


def test_render_chunk_list_numbers_and_maps_labels():
    chunks = [_make_chunk("doc-a::heading::0"), _make_chunk("doc-b::heading::0")]

    text, label_to_chunk_id = render_chunk_list(chunks)

    assert "[1]" in text and "[2]" in text
    assert label_to_chunk_id == {1: "doc-a::heading::0", 2: "doc-b::heading::0"}


def test_parse_generation_response_keeps_valid_citations():
    label_to_chunk_id = {1: "doc-a::heading::0", 2: "doc-b::heading::0"}
    payload = {
        "statements": [{"text": "The limit is 300/min.", "citations": [1, 2]}],
        "unsupported": ["Some other aspect"],
        "no_answer": False,
    }

    statements, unsupported, no_answer = _parse_generation_response(payload, label_to_chunk_id)

    assert len(statements) == 1
    assert [c.chunk_id for c in statements[0].citations] == ["doc-a::heading::0", "doc-b::heading::0"]
    assert unsupported == ["Some other aspect"]
    assert no_answer is False


def test_parse_generation_response_drops_hallucinated_labels():
    label_to_chunk_id = {1: "doc-a::heading::0"}
    payload = {"statements": [{"text": "Claim.", "citations": [1, 99]}]}

    statements, _, _ = _parse_generation_response(payload, label_to_chunk_id)

    assert [c.chunk_id for c in statements[0].citations] == ["doc-a::heading::0"]


def test_parse_generation_response_no_answer_passthrough():
    payload = {"statements": [], "unsupported": [], "no_answer": True}
    statements, unsupported, no_answer = _parse_generation_response(payload, {})
    assert statements == []
    assert no_answer is True


def test_render_answer_text_appends_citation_markers():
    statements = [
        Statement(text="Claim one.", citations=[CitedChunk(label=1, chunk_id="a")]),
        Statement(text="Claim two.", citations=[]),
    ]
    text = render_answer_text(statements)
    assert "Claim one. [1]" in text
    assert "Claim two." in text


def test_parse_verdicts_pairs_by_index():
    payload = {"verdicts": [{"index": 0, "supported": True, "reason": "matches"}, {"index": 1, "supported": False, "reason": "off-topic"}]}
    verdicts = _parse_verdicts(payload, num_pairs=2)
    assert verdicts == [(True, "matches"), (False, "off-topic")]


def test_parse_verdicts_fails_closed_on_missing_or_malformed():
    payload = {"verdicts": [{"index": 0, "supported": True, "reason": "ok"}, {"index": 1, "supported": "not-a-bool!"}]}
    verdicts = _parse_verdicts(payload, num_pairs=3)
    assert verdicts[0] == (True, "ok")
    assert verdicts[1] == (True, "")  # bool("not-a-bool!") is True — malformed but not missing
    assert verdicts[2] == (False, "unable to verify")  # index 2 never showed up at all


def test_compute_confidence_high_when_fully_supported():
    statements = [
        Statement(text="A", citations=[CitedChunk(label=1, chunk_id="a", supported=True)]),
        Statement(text="B", citations=[CitedChunk(label=2, chunk_id="b", supported=True)]),
    ]
    confidence, breakdown = compute_confidence(statements, {"a": 0.9, "b": 0.8}, no_answer=False)

    assert confidence > 0.7
    assert breakdown["citation_support_rate"] == 1.0
    assert breakdown["completeness"] == 1.0


def test_compute_confidence_penalizes_uncited_statements():
    statements = [
        Statement(text="Cited claim", citations=[CitedChunk(label=1, chunk_id="a", supported=True)]),
        Statement(text="Uncited claim", citations=[]),
    ]
    confidence, breakdown = compute_confidence(statements, {"a": 0.9}, no_answer=False)

    assert breakdown["completeness"] == 0.5
    assert confidence < 1.0


def test_compute_confidence_zero_when_no_answer():
    confidence, breakdown = compute_confidence([], {}, no_answer=True)
    assert confidence == 0.0
    assert breakdown == {"citation_support_rate": 0.0, "retrieval_score": 0.0, "completeness": 0.0}

    # Even with fully-supported statements, no_answer=True forces confidence to zero.
    statements = [Statement(text="Claim", citations=[CitedChunk(label=1, chunk_id="a", supported=True)])]
    confidence, _ = compute_confidence(statements, {"a": 1.0}, no_answer=True)
    assert confidence == 0.0


def test_compute_confidence_low_when_citations_unsupported():
    statements = [Statement(text="Claim", citations=[CitedChunk(label=1, chunk_id="a", supported=False)])]
    confidence, breakdown = compute_confidence(statements, {"a": 0.9}, no_answer=False)
    assert breakdown["citation_support_rate"] == 0.0
    assert confidence < 0.7


def test_generate_answer_treats_malformed_json_as_no_answer():
    chunks = [_make_chunk("doc-a::heading::0")]
    client = _fake_client('{"statements": [{"text": "cut off mid')  # truncated JSON

    statements, unsupported, no_answer = generate_answer(client, "gpt-4o-mini", "some question", chunks)

    assert statements == []
    assert no_answer is True
    assert unsupported  # explains the parse failure rather than silently returning nothing


def test_verify_citations_fails_closed_on_malformed_json():
    chunk = _make_chunk("doc-a::heading::0")
    statement = Statement(text="Claim", citations=[CitedChunk(label=1, chunk_id=chunk.chunk_id)])
    client = _fake_client('{"verdicts": [{"index": 0, "supported": tr')  # truncated JSON

    verify_citations(client, "gpt-4o-mini", "some question", [statement], [chunk])

    assert statement.citations[0].supported is False
    assert statement.citations[0].reason == "unable to verify"


def test_short_circuit_triggers_on_genuinely_low_rerank_score():
    chunks = [_make_chunk("doc-a::heading::0")]
    chunks[0].rerank_score = 0.1
    assert should_short_circuit_to_no_answer(chunks, use_rerank=True, threshold=0.3) is True


def test_short_circuit_does_not_trigger_when_rerank_score_missing():
    # Regression test: a chunk with rerank_score=None means reranking failed/fell back
    # (e.g. malformed judge JSON), not that the reranker judged it irrelevant. Previously
    # `chunks[0].rerank_score or 0.0` coerced None to 0.0 and wrongly auto-refused answerable
    # questions whenever the reranker call degraded — this must proceed to generation instead.
    chunks = [_make_chunk("doc-a::heading::0")]
    chunks[0].rerank_score = None
    assert should_short_circuit_to_no_answer(chunks, use_rerank=True, threshold=0.3) is False


def test_short_circuit_triggers_on_empty_chunks():
    assert should_short_circuit_to_no_answer([], use_rerank=True, threshold=0.3) is True


def test_short_circuit_never_triggers_when_rerank_disabled():
    chunks = [_make_chunk("doc-a::heading::0")]
    chunks[0].rerank_score = 0.0
    assert should_short_circuit_to_no_answer(chunks, use_rerank=False, threshold=0.3) is False

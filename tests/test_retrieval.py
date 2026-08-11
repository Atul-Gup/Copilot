import json
from pathlib import Path
from types import SimpleNamespace

from rank_bm25 import BM25Okapi

from copilot.retrieval.chunk_store import RetrievedChunk, hydrate, load_chunk_store
from copilot.retrieval.fusion import reciprocal_rank_fusion
from copilot.retrieval.rerank import llm_rerank
from copilot.retrieval.sparse import BM25Index, sparse_search
from copilot.text_utils import tokenize


def _fake_client(content: str):
    def create(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_rrf_combines_overlapping_lists():
    ranked_lists = {
        "dense": ["a", "b", "c"],
        "sparse": ["b", "a", "d"],
    }
    fused = reciprocal_rank_fusion(ranked_lists, k=60)
    fused_ids = [chunk_id for chunk_id, _ in fused]

    # "a" and "b" appear in both lists near the top, so they should outrank "c"/"d",
    # which only appear in one list each.
    assert set(fused_ids[:2]) == {"a", "b"}
    assert fused_ids[2:] == ["c", "d"] or fused_ids[2:] == ["d", "c"]


def test_rrf_item_only_in_one_list_still_included():
    ranked_lists = {"dense": ["x"], "sparse": []}
    fused = reciprocal_rank_fusion(ranked_lists, k=60)
    assert fused == [("x", 1 / 61)]


def test_rrf_weights_favor_higher_weighted_list():
    ranked_lists = {"dense": ["a", "b"], "sparse": ["b", "a"]}
    fused = reciprocal_rank_fusion(ranked_lists, weights={"dense": 10.0, "sparse": 1.0}, k=60)
    fused_ids = [chunk_id for chunk_id, _ in fused]
    # "a" ranks 1st in the heavily-weighted dense list, so it should come out on top.
    assert fused_ids[0] == "a"


def test_rrf_empty_lists_returns_empty():
    assert reciprocal_rank_fusion({"dense": [], "sparse": []}) == []


SAMPLE_RECORD = {
    "doc_id": "sample-doc",
    "source_name": "Sample Doc",
    "doc_type": "faq",
    "section": "Sample",
    "last_updated": "2025-01-15",
    "access_level": "public",
    "chunk_id": "sample-doc::heading::0",
    "strategy": "heading",
    "text": "some chunk text",
    "heading_path": "Sample Doc > Section",
    "token_count": 5,
}


def _write_chunks_jsonl(tmp_path: Path, records: list[dict]) -> Path:
    path = tmp_path / "chunks.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")
    return path


def test_load_chunk_store_and_hydrate(tmp_path):
    path = _write_chunks_jsonl(tmp_path, [SAMPLE_RECORD])
    store = load_chunk_store(path)

    chunk = hydrate("sample-doc::heading::0", store, dense_distance=0.2, dense_similarity=0.8)

    assert chunk.chunk_id == "sample-doc::heading::0"
    assert chunk.source_name == "Sample Doc"
    assert chunk.access_level == "public"
    assert chunk.dense_distance == 0.2
    assert chunk.dense_similarity == 0.8
    assert chunk.sparse_score is None


def test_sparse_search_ranks_by_relevance():
    docs = {
        "a": "the api rate limit is 300 requests per minute",
        "b": "how do I reset my account password",
        "c": "rate limit errors return a 429 status code",
    }
    chunk_ids = list(docs.keys())
    bm25 = BM25Okapi([tokenize(text) for text in docs.values()])
    index = BM25Index(bm25=bm25, chunk_ids=chunk_ids)

    results = sparse_search(index, "rate limit", k=3)
    result_ids = [chunk_id for chunk_id, _ in results]

    assert result_ids[0] in {"a", "c"}
    assert "b" not in result_ids[:2]


def test_sparse_search_respects_allowed_ids_filter():
    docs = {"a": "rate limit info", "b": "rate limit info internal only"}
    bm25 = BM25Okapi([tokenize(text) for text in docs.values()])
    index = BM25Index(bm25=bm25, chunk_ids=list(docs.keys()))

    results = sparse_search(index, "rate limit", k=5, allowed_ids={"a"})

    assert [chunk_id for chunk_id, _ in results] == ["a"]


def _candidate(chunk_id: str):
    return RetrievedChunk(
        chunk_id=chunk_id,
        doc_id=chunk_id,
        text="some candidate text",
        heading_path="Doc > Section",
        strategy="heading",
        source_name="Doc",
        doc_type="faq",
        section="Section",
        last_updated="2025-01-01",
        access_level="public",
    )


def test_llm_rerank_falls_back_to_fused_order_on_malformed_json():
    candidates = [_candidate("a"), _candidate("b"), _candidate("c")]
    client = _fake_client('{"ranked": [{"chunk_id": "a", "score": 0.9}, unterminated')  # truncated JSON

    result = llm_rerank(client, "gpt-4o-mini", "some query", candidates, top_k=2)

    # Falls back to the pre-rerank (fused) order rather than crashing.
    assert [c.chunk_id for c in result] == ["a", "b"]

import pickle
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

from copilot.text_utils import tokenize


@dataclass
class BM25Index:
    bm25: BM25Okapi
    chunk_ids: list[str]


def load_bm25_index(path: Path) -> BM25Index:
    with path.open("rb") as f:
        data = pickle.load(f)
    return BM25Index(bm25=data["bm25"], chunk_ids=data["chunk_ids"])


def sparse_search(
    index: BM25Index, query: str, k: int, allowed_ids: set[str] | None = None
) -> list[tuple[str, float]]:
    """Returns [(chunk_id, score), ...] ordered highest-first. `allowed_ids`, when given,
    restricts results to that set (used for access-level filtering, since BM25 has no
    native filter)."""
    scores = index.bm25.get_scores(tokenize(query))
    pairs = list(zip(index.chunk_ids, scores))
    if allowed_ids is not None:
        pairs = [(chunk_id, score) for chunk_id, score in pairs if chunk_id in allowed_ids]
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs[:k]

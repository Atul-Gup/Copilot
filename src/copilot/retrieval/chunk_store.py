import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RetrievedChunk:
    chunk_id: str
    doc_id: str
    text: str
    heading_path: str
    strategy: str
    source_name: str
    doc_type: str
    section: str
    last_updated: str
    access_level: str

    dense_distance: float | None = None
    dense_similarity: float | None = None
    sparse_score: float | None = None
    rrf_score: float | None = None
    rerank_score: float | None = None


ChunkStore = dict[str, dict]


def load_chunk_store(chunks_path: Path) -> ChunkStore:
    store: ChunkStore = {}
    with chunks_path.open(encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            store[record["chunk_id"]] = record
    return store


def hydrate(chunk_id: str, store: ChunkStore, **scores: float | None) -> RetrievedChunk:
    record = store[chunk_id]
    return RetrievedChunk(
        chunk_id=record["chunk_id"],
        doc_id=record["doc_id"],
        text=record["text"],
        heading_path=record["heading_path"],
        strategy=record["strategy"],
        source_name=record["source_name"],
        doc_type=record["doc_type"],
        section=record["section"],
        last_updated=record["last_updated"],
        access_level=record["access_level"],
        **scores,
    )

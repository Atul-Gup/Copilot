import json
import pickle
from pathlib import Path

import chromadb
from openai import OpenAI
from rank_bm25 import BM25Okapi
from tqdm import tqdm

from copilot.config import Settings
from copilot.ingestion.chunking import Chunk, Strategy, chunk_document, count_tokens
from copilot.ingestion.loaders import load_corpus
from copilot.text_utils import tokenize

# OpenAI published pricing for text-embedding-3-small, per 1M input tokens.
_EMBEDDING_PRICE_PER_MILLION_TOKENS = 0.02


def chunk_to_record(chunk: Chunk) -> dict:
    return {
        **chunk.metadata.model_dump(mode="json"),
        "chunk_id": chunk.chunk_id,
        "strategy": chunk.strategy,
        "text": chunk.text,
        "heading_path": chunk.heading_path,
        "token_count": chunk.token_count,
    }


def build_chunks(
    raw_dir: Path,
    strategies: set[Strategy],
    heading_max_tokens: int,
    fixed_tokens: int,
    fixed_overlap: int,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for doc in load_corpus(raw_dir):
        chunks.extend(
            chunk_document(
                doc,
                strategies=strategies,
                heading_max_tokens=heading_max_tokens,
                fixed_tokens=fixed_tokens,
                fixed_overlap=fixed_overlap,
            )
        )
    return chunks


def write_chunks_jsonl(chunks: list[Chunk], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk_to_record(chunk)) + "\n")


def embed_chunks(client: OpenAI, model: str, chunks: list[Chunk], batch_size: int = 100) -> list[list[float]]:
    embeddings: list[list[float]] = []
    for i in tqdm(range(0, len(chunks), batch_size), desc="Embedding chunks"):
        batch = chunks[i : i + batch_size]
        response = client.embeddings.create(model=model, input=[c.text for c in batch])
        embeddings.extend(item.embedding for item in response.data)
    return embeddings


def _chunk_metadata_for_chroma(chunk: Chunk) -> dict:
    meta = chunk.metadata.model_dump(mode="json")
    meta.update(strategy=chunk.strategy, heading_path=chunk.heading_path, token_count=chunk.token_count)
    return meta


def build_chroma_index(persist_dir: Path, collection_name: str, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(
        path=str(persist_dir), settings=chromadb.Settings(anonymized_telemetry=False)
    )
    # Force the brute-force (numpy) query path instead of the native hnswlib index: hnswlib's
    # add_items crashes with an access violation on this Windows/Anaconda setup regardless of
    # input, and chromadb only calls into it once a collection crosses hnsw:batch_size (100
    # by default). Brute-force search is exact and plenty fast at this corpus's scale.
    collection = client.create_collection(
        collection_name, metadata={"hnsw:batch_size": 1_000_000, "hnsw:sync_threshold": 1_000_000}
    )
    ids = [c.chunk_id for c in chunks]
    documents = [c.text for c in chunks]
    metadatas = [_chunk_metadata_for_chroma(c) for c in chunks]
    batch_size = 500
    for i in range(0, len(ids), batch_size):
        collection.add(
            ids=ids[i : i + batch_size],
            embeddings=embeddings[i : i + batch_size],
            metadatas=metadatas[i : i + batch_size],
            documents=documents[i : i + batch_size],
        )


def build_bm25_index(chunks: list[Chunk], path: Path) -> None:
    tokenized = [tokenize(c.text) for c in chunks]
    bm25 = BM25Okapi(tokenized)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        pickle.dump({"bm25": bm25, "chunk_ids": [c.chunk_id for c in chunks]}, f)


def run_ingestion(settings: Settings, raw_dir: Path, strategies: set[Strategy]) -> dict:
    chunks = build_chunks(
        raw_dir,
        strategies=strategies,
        heading_max_tokens=settings.heading_max_chunk_tokens,
        fixed_tokens=settings.fixed_chunk_tokens,
        fixed_overlap=settings.fixed_chunk_overlap,
    )
    write_chunks_jsonl(chunks, settings.chunks_path)

    client = OpenAI(api_key=settings.openai_api_key)
    embeddings = embed_chunks(client, settings.embedding_model, chunks)

    build_chroma_index(settings.chroma_persist_dir, settings.chroma_collection, chunks, embeddings)
    build_bm25_index(chunks, settings.bm25_index_path)

    total_tokens = sum(count_tokens(c.text) for c in chunks)
    per_strategy = {strat: sum(1 for c in chunks if c.strategy == strat) for strat in sorted(strategies)}

    return {
        "num_docs": len({c.doc_id for c in chunks}),
        "num_chunks": len(chunks),
        "per_strategy": per_strategy,
        "total_tokens": total_tokens,
        "estimated_embedding_cost_usd": round(total_tokens / 1_000_000 * _EMBEDDING_PRICE_PER_MILLION_TOKENS, 4),
        "sample_chunks": chunks[:3],
    }

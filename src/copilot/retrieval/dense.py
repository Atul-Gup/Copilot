from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection
from openai import OpenAI


def get_collection(persist_dir: Path, collection_name: str) -> Collection:
    client = chromadb.PersistentClient(
        path=str(persist_dir), settings=chromadb.Settings(anonymized_telemetry=False)
    )
    return client.get_collection(collection_name)


def dense_search(
    collection: Collection,
    client: OpenAI,
    embedding_model: str,
    query: str,
    k: int,
    where: dict | None = None,
) -> list[tuple[str, float]]:
    """Returns [(chunk_id, distance), ...] ordered nearest-first. Chroma's cosine space
    returns distance in [0, 2]; similarity = 1 - distance is derived by the caller."""
    query_embedding = client.embeddings.create(model=embedding_model, input=[query]).data[0].embedding
    result = collection.query(query_embeddings=[query_embedding], n_results=k, where=where)
    ids = result["ids"][0]
    distances = result["distances"][0]
    return list(zip(ids, distances))

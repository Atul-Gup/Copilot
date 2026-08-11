from openai import OpenAI

from copilot.config import Settings
from copilot.retrieval.chunk_store import ChunkStore, RetrievedChunk, hydrate, load_chunk_store
from copilot.retrieval.dense import dense_search, get_collection
from copilot.retrieval.fusion import reciprocal_rank_fusion
from copilot.retrieval.rerank import llm_rerank
from copilot.retrieval.sparse import BM25Index, load_bm25_index, sparse_search


class RetrievalContext:
    """Loads the indexes once so repeated queries don't hit disk/OpenAI redundantly."""

    def __init__(self, settings: Settings):
        self.settings = settings
        # Eval runs make hundreds of sequential calls over several minutes; a higher retry
        # count absorbs transient network blips (seen in practice: a mid-run DNS failure)
        # without needing to restart the whole run.
        self.client = OpenAI(api_key=settings.openai_api_key, max_retries=5)
        self.collection = get_collection(settings.chroma_persist_dir, settings.chroma_collection)
        self.bm25_index: BM25Index = load_bm25_index(settings.bm25_index_path)
        self.chunk_store: ChunkStore = load_chunk_store(settings.chunks_path)

    def public_chunk_ids(self) -> set[str]:
        return {cid for cid, rec in self.chunk_store.items() if rec["access_level"] == "public"}


def hybrid_search(
    ctx: RetrievalContext,
    query: str,
    dense_k: int | None = None,
    sparse_k: int | None = None,
    rrf_k: int | None = None,
    weights: dict[str, float] | None = None,
    rerank_candidates: int | None = None,
    final_k: int | None = None,
    use_rerank: bool = True,
    include_internal: bool = False,
) -> list[RetrievedChunk]:
    s = ctx.settings
    dense_k = dense_k or s.dense_k
    sparse_k = sparse_k or s.sparse_k
    rrf_k = rrf_k or s.rrf_k
    weights = weights or {"dense": s.dense_weight, "sparse": s.sparse_weight}
    rerank_candidates = rerank_candidates or s.rerank_candidates
    final_k = final_k or s.final_k

    where = None if include_internal else {"access_level": "public"}
    allowed_ids = None if include_internal else ctx.public_chunk_ids()

    dense_hits = dense_search(ctx.collection, ctx.client, s.embedding_model, query, dense_k, where=where)
    sparse_hits = sparse_search(ctx.bm25_index, query, sparse_k, allowed_ids=allowed_ids)

    dense_distances = dict(dense_hits)
    sparse_scores = dict(sparse_hits)

    fused = reciprocal_rank_fusion(
        {"dense": [chunk_id for chunk_id, _ in dense_hits], "sparse": [chunk_id for chunk_id, _ in sparse_hits]},
        weights=weights,
        k=rrf_k,
    )

    candidates = []
    for chunk_id, rrf_score in fused[:rerank_candidates]:
        distance = dense_distances.get(chunk_id)
        candidates.append(
            hydrate(
                chunk_id,
                ctx.chunk_store,
                dense_distance=distance,
                dense_similarity=(1 - distance) if distance is not None else None,
                sparse_score=sparse_scores.get(chunk_id),
                rrf_score=rrf_score,
            )
        )

    if use_rerank:
        return llm_rerank(ctx.client, s.chat_model, query, candidates, top_k=final_k)
    return candidates[:final_k]


def dense_only_search(
    ctx: RetrievalContext, query: str, k: int | None = None, include_internal: bool = False
) -> list[RetrievedChunk]:
    k = k or ctx.settings.final_k
    where = None if include_internal else {"access_level": "public"}
    hits = dense_search(ctx.collection, ctx.client, ctx.settings.embedding_model, query, k, where=where)
    return [hydrate(cid, ctx.chunk_store, dense_distance=dist, dense_similarity=1 - dist) for cid, dist in hits]


def sparse_only_search(
    ctx: RetrievalContext, query: str, k: int | None = None, include_internal: bool = False
) -> list[RetrievedChunk]:
    k = k or ctx.settings.final_k
    allowed_ids = None if include_internal else ctx.public_chunk_ids()
    hits = sparse_search(ctx.bm25_index, query, k, allowed_ids=allowed_ids)
    return [hydrate(cid, ctx.chunk_store, sparse_score=score) for cid, score in hits]

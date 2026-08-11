def reciprocal_rank_fusion(
    ranked_lists: dict[str, list[str]],
    weights: dict[str, float] | None = None,
    k: int = 60,
) -> list[tuple[str, float]]:
    """Standard RRF: score(d) = sum over lists containing d of weight[list] / (k + rank).
    Returns [(chunk_id, fused_score), ...] sorted highest-first."""
    weights = weights if weights is not None else {name: 1.0 for name in ranked_lists}
    scores: dict[str, float] = {}
    for name, ranked_ids in ranked_lists.items():
        weight = weights.get(name, 1.0)
        for rank, chunk_id in enumerate(ranked_ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + weight / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)

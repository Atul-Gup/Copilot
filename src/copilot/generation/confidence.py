from copilot.generation.types import Statement

_CITATION_WEIGHT = 0.4
_RETRIEVAL_WEIGHT = 0.3
_COMPLETENESS_WEIGHT = 0.3


def compute_confidence(
    statements: list[Statement],
    chunk_relevance: dict[str, float],
    no_answer: bool,
) -> tuple[float, dict]:
    """Weighted average of citation support rate, retrieval strength of the chunks actually
    cited, and answer completeness (fraction of statements with at least one citation).
    Forced to 0 whenever no_answer is set or nothing was generated."""
    if no_answer or not statements:
        return 0.0, {"citation_support_rate": 0.0, "retrieval_score": 0.0, "completeness": 0.0}

    all_citations = [c for s in statements for c in s.citations]

    citation_support_rate = (
        sum(1 for c in all_citations if c.supported) / len(all_citations) if all_citations else 0.0
    )
    # chunk_relevance is typically the reranker's 0-1 score per cited chunk_id; falls back to
    # 0.0 for chunks with no comparable score (e.g. reranking was skipped for this query).
    cited_scores = [chunk_relevance.get(c.chunk_id, 0.0) for c in all_citations]
    retrieval_score = sum(cited_scores) / len(cited_scores) if cited_scores else 0.0

    completeness = sum(1 for s in statements if s.citations) / len(statements)

    confidence = (
        _CITATION_WEIGHT * citation_support_rate
        + _RETRIEVAL_WEIGHT * retrieval_score
        + _COMPLETENESS_WEIGHT * completeness
    )
    breakdown = {
        "citation_support_rate": round(citation_support_rate, 3),
        "retrieval_score": round(retrieval_score, 3),
        "completeness": round(completeness, 3),
    }
    return round(confidence, 3), breakdown

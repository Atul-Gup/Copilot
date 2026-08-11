import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from copilot.config import settings
from copilot.retrieval.chunk_store import RetrievedChunk
from copilot.retrieval.pipeline import RetrievalContext, dense_only_search, hybrid_search, sparse_only_search


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manually test retrieval against the built indexes.")
    parser.add_argument("query", help="The question to search for")
    parser.add_argument("--mode", choices=["dense", "sparse", "hybrid"], default="hybrid")
    parser.add_argument("--k", type=int, default=None, help="Number of results to return")
    parser.add_argument("--no-rerank", action="store_true", help="Skip the LLM reranking pass (hybrid mode only)")
    parser.add_argument("--include-internal", action="store_true", help="Include internal-only documents")
    return parser.parse_args()


def print_results(results: list[RetrievedChunk]) -> None:
    if not results:
        print("(no results)")
        return
    for i, r in enumerate(results, start=1):
        scores = []
        if r.dense_similarity is not None:
            scores.append(f"dense_sim={r.dense_similarity:.3f}")
        if r.sparse_score is not None:
            scores.append(f"sparse={r.sparse_score:.3f}")
        if r.rrf_score is not None:
            scores.append(f"rrf={r.rrf_score:.4f}")
        if r.rerank_score is not None:
            scores.append(f"rerank={r.rerank_score:.3f}")
        snippet = r.text[:150].replace("\n", " ")
        print(f"{i}. [{r.chunk_id}] {' '.join(scores)}")
        print(f"   {r.source_name} ({r.access_level}, updated {r.last_updated}) > {r.heading_path}")
        print(f"   {snippet}...")
        print()


def main() -> None:
    args = parse_args()
    ctx = RetrievalContext(settings)

    if args.mode == "dense":
        results = dense_only_search(ctx, args.query, k=args.k, include_internal=args.include_internal)
    elif args.mode == "sparse":
        results = sparse_only_search(ctx, args.query, k=args.k, include_internal=args.include_internal)
    else:
        results = hybrid_search(
            ctx,
            args.query,
            final_k=args.k,
            use_rerank=not args.no_rerank,
            include_internal=args.include_internal,
        )

    print(f"Query: {args.query!r} (mode={args.mode}, include_internal={args.include_internal})\n")
    print_results(results)


if __name__ == "__main__":
    main()

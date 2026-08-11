import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from copilot.config import settings
from copilot.ingestion.index_builder import run_ingestion


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest the support corpus into the dense + sparse indexes.")
    parser.add_argument("--source", type=Path, default=settings.raw_dir, help="Directory of source documents")
    parser.add_argument("--rebuild", action="store_true", help="Wipe existing indexes before rebuilding")
    parser.add_argument(
        "--chunk-strategy",
        choices=["heading", "fixed", "both"],
        default="both",
        help="Which chunking strategy/strategies to index",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if settings.chunks_path.exists() and not args.rebuild:
        raise SystemExit(
            f"{settings.chunks_path} already exists. Pass --rebuild to wipe and regenerate the indexes."
        )
    if args.rebuild and settings.processed_dir.exists():
        shutil.rmtree(settings.processed_dir)

    strategies = {"heading", "fixed"} if args.chunk_strategy == "both" else {args.chunk_strategy}

    print(f"Ingesting documents from {args.source} (strategies={sorted(strategies)})...")
    stats = run_ingestion(settings, args.source, strategies)

    print()
    print(f"Documents indexed:      {stats['num_docs']}")
    print(f"Chunks created:         {stats['num_chunks']}")
    for strategy, count in stats["per_strategy"].items():
        print(f"  - {strategy}: {count}")
    print(f"Total tokens embedded:  {stats['total_tokens']:,}")
    print(f"Estimated embedding cost: ${stats['estimated_embedding_cost_usd']}")
    print()
    print("Sample chunks:")
    for chunk in stats["sample_chunks"]:
        preview = chunk.text[:120].replace("\n", " ")
        print(f"  [{chunk.chunk_id}] ({chunk.heading_path}) {preview}...")


if __name__ == "__main__":
    main()

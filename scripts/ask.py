import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from copilot.config import settings
from copilot.generation.answer import answer_question
from copilot.retrieval.pipeline import RetrievalContext


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ask the support knowledge copilot a question.")
    parser.add_argument("question")
    parser.add_argument("--include-internal", action="store_true")
    parser.add_argument("--no-rerank", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ctx = RetrievalContext(settings)

    result = answer_question(
        ctx, args.question, include_internal=args.include_internal, use_rerank=not args.no_rerank
    )

    print(f"Question: {result.question}\n")

    if result.no_answer:
        print("No answer found in the docs.\n")
        print("Closest matching sections:")
        for chunk in result.retrieved_chunks[:5]:
            print(f"  - {chunk.source_name} > {chunk.heading_path} ({chunk.access_level}, updated {chunk.last_updated})")
    else:
        print("Answer:")
        print(result.answer)
        print()
        print("Citations:")
        seen = set()
        for statement in result.statements:
            for cited in statement.citations:
                if cited.chunk_id in seen:
                    continue
                seen.add(cited.chunk_id)
                chunk = next(c for c in result.retrieved_chunks if c.chunk_id == cited.chunk_id)
                verdict = "VERIFIED" if cited.supported else "NOT SUPPORTED"
                print(f"  [{cited.label}] {verdict} — {chunk.source_name} > {chunk.heading_path}")
                if cited.reason:
                    print(f"       {cited.reason}")

        if result.unsupported:
            print("\nWhat I could not verify:")
            for item in result.unsupported:
                print(f"  - {item}")

    print("\nConfidence:", result.confidence)
    for key, value in result.confidence_breakdown.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()

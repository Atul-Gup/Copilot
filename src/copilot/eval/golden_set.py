from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class GoldenQuestion:
    id: str
    category: str
    question: str
    expected_doc_ids: list[str]
    expected_answer_summary: str
    expects_no_answer: bool


def load_golden_set(path: Path) -> list[GoldenQuestion]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [
        GoldenQuestion(
            id=item["id"],
            category=item["category"],
            question=item["question"],
            expected_doc_ids=item.get("expected_doc_ids", []),
            expected_answer_summary=item.get("expected_answer_summary", ""),
            expects_no_answer=bool(item.get("expects_no_answer", False)),
        )
        for item in raw
    ]

from dataclasses import dataclass, field

from copilot.retrieval.chunk_store import RetrievedChunk


@dataclass
class CitedChunk:
    label: int
    chunk_id: str
    supported: bool | None = None
    reason: str | None = None


@dataclass
class Statement:
    text: str
    citations: list[CitedChunk] = field(default_factory=list)


@dataclass
class AnswerResult:
    question: str
    answer: str
    statements: list[Statement]
    unsupported: list[str]
    no_answer: bool
    confidence: float
    confidence_breakdown: dict
    retrieved_chunks: list[RetrievedChunk]

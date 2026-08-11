from dataclasses import dataclass


@dataclass
class EvalResult:
    question_id: str
    category: str
    retrieval_hit: bool
    no_answer_expected: bool
    no_answer_actual: bool
    confidence: float
    confidence_breakdown: dict
    citation_support_rate: float
    answer_correct: bool | None = None  # filled in by the batched judge; None until then

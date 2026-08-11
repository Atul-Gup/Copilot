import json

from openai import OpenAI

from copilot.generation.citation_check import verify_citations
from copilot.generation.confidence import compute_confidence
from copilot.generation.prompts import SYSTEM_PROMPT, build_user_prompt
from copilot.generation.types import AnswerResult, CitedChunk, Statement
from copilot.retrieval.chunk_store import RetrievedChunk
from copilot.retrieval.pipeline import RetrievalContext, hybrid_search


def _parse_generation_response(payload: dict, label_to_chunk_id: dict[int, str]) -> tuple[list[Statement], list[str], bool]:
    statements: list[Statement] = []
    for raw in payload.get("statements", []):
        text = str(raw.get("text", "")).strip()
        if not text:
            continue
        citations: list[CitedChunk] = []
        for label in raw.get("citations", []):
            try:
                label = int(label)
            except (TypeError, ValueError):
                continue
            chunk_id = label_to_chunk_id.get(label)
            if chunk_id is None:
                continue  # out-of-range/hallucinated label — drop rather than guess
            citations.append(CitedChunk(label=label, chunk_id=chunk_id))
        statements.append(Statement(text=text, citations=citations))

    unsupported = [str(u) for u in payload.get("unsupported", [])]
    no_answer = bool(payload.get("no_answer", False))
    return statements, unsupported, no_answer


def generate_answer(
    client: OpenAI, chat_model: str, question: str, chunks: list[RetrievedChunk]
) -> tuple[list[Statement], list[str], bool]:
    user_prompt, label_to_chunk_id = build_user_prompt(question, chunks)
    response = client.chat.completions.create(
        model=chat_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=3000,
    )
    try:
        payload = json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, TypeError):
        # Malformed/truncated generation response — treat as no-answer rather than
        # crash the pipeline; the caller still gets the retrieved chunks back.
        return [], ["The generated response could not be parsed."], True
    return _parse_generation_response(payload, label_to_chunk_id)


def render_answer_text(statements: list[Statement]) -> str:
    lines = []
    for s in statements:
        marker = "".join(f"[{c.label}]" for c in s.citations)
        lines.append(f"{s.text} {marker}".rstrip())
    return "\n\n".join(lines)


def _no_answer_result(question: str, chunks: list[RetrievedChunk]) -> AnswerResult:
    confidence, breakdown = compute_confidence([], {}, no_answer=True)
    return AnswerResult(
        question=question,
        answer="",
        statements=[],
        unsupported=[],
        no_answer=True,
        confidence=confidence,
        confidence_breakdown=breakdown,
        retrieved_chunks=chunks,
    )


def should_short_circuit_to_no_answer(chunks: list[RetrievedChunk], use_rerank: bool, threshold: float) -> bool:
    """Cheaper and more honest than generating from context the reranker itself judged weak.
    Only gated when reranking is on, since rerank_score is the only 0-1-normalized signal.
    rerank_score is None (not 0.0) when reranking itself failed/fell back (e.g. malformed
    judge JSON) — that must NOT be treated as "judged irrelevant," or an infrastructure
    hiccup silently refuses answerable questions. Only gate on an actual low score."""
    if not use_rerank:
        return False
    if not chunks:
        return True
    return chunks[0].rerank_score is not None and chunks[0].rerank_score < threshold


def answer_question(
    ctx: RetrievalContext,
    question: str,
    include_internal: bool = False,
    use_rerank: bool = True,
) -> AnswerResult:
    settings = ctx.settings
    chunks = hybrid_search(ctx, question, use_rerank=use_rerank, include_internal=include_internal)

    if should_short_circuit_to_no_answer(chunks, use_rerank, settings.no_answer_retrieval_threshold):
        return _no_answer_result(question, chunks)

    statements, unsupported, no_answer = generate_answer(ctx.client, settings.chat_model, question, chunks)

    if not no_answer and statements:
        verify_citations(ctx.client, settings.chat_model, question, statements, chunks)

    # Same None-vs-0.0 distinction here: only average in chunks with a real rerank score.
    chunk_relevance = {c.chunk_id: c.rerank_score for c in chunks if c.rerank_score is not None}
    confidence, breakdown = compute_confidence(statements, chunk_relevance, no_answer=no_answer)

    return AnswerResult(
        question=question,
        answer=render_answer_text(statements),
        statements=statements,
        unsupported=unsupported,
        no_answer=no_answer,
        confidence=confidence,
        confidence_breakdown=breakdown,
        retrieved_chunks=chunks,
    )

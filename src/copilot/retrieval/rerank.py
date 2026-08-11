import json

from openai import OpenAI

from copilot.retrieval.chunk_store import RetrievedChunk

_MAX_CHARS_PER_CANDIDATE = 600

_SYSTEM_PROMPT = (
    "You are a search relevance judge for a support knowledge base. Given a user "
    "question and a numbered list of candidate passages, score how relevant each "
    "passage is to answering the question, from 0.0 (irrelevant) to 1.0 (directly "
    "answers it). Respond with JSON only."
)


def _build_prompt(query: str, candidates: list[RetrievedChunk]) -> str:
    lines = [f"Question: {query}", "", "Candidates:"]
    for i, c in enumerate(candidates):
        snippet = c.text[:_MAX_CHARS_PER_CANDIDATE]
        lines.append(f"[{i}] chunk_id={c.chunk_id}\n{snippet}")
    lines.append(
        '\nRespond with JSON: {"ranked": [{"chunk_id": "...", "score": 0.0}, ...]}, '
        "listing every candidate exactly once, ordered most to least relevant."
    )
    return "\n\n".join(lines)


def llm_rerank(
    client: OpenAI,
    chat_model: str,
    query: str,
    candidates: list[RetrievedChunk],
    top_k: int,
) -> list[RetrievedChunk]:
    if not candidates:
        return []

    valid_ids = {c.chunk_id for c in candidates}
    by_id = {c.chunk_id: c for c in candidates}

    response = client.chat.completions.create(
        model=chat_model,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_prompt(query, candidates)},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=4000,
    )
    try:
        payload = json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, TypeError):
        # Malformed/truncated JSON from the model — fall back to the pre-rerank fused
        # order below rather than crashing the whole pipeline over a ranking step.
        payload = {}
    ranked_raw = payload.get("ranked", [])

    reranked: list[RetrievedChunk] = []
    seen: set[str] = set()
    for entry in ranked_raw:
        chunk_id = entry.get("chunk_id")
        if chunk_id not in valid_ids or chunk_id in seen:
            continue
        chunk = by_id[chunk_id]
        chunk.rerank_score = float(entry.get("score", 0.0))
        reranked.append(chunk)
        seen.add(chunk_id)

    # The LLM can omit or hallucinate chunk_ids; fill any remaining slots from the
    # original fused order so we still return top_k results.
    if len(reranked) < top_k:
        for chunk in candidates:
            if chunk.chunk_id not in seen:
                reranked.append(chunk)
                seen.add(chunk.chunk_id)
            if len(reranked) >= top_k:
                break

    return reranked[:top_k]

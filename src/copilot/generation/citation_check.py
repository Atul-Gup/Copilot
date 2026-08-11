import json

from openai import OpenAI

from copilot.generation.types import CitedChunk, Statement
from copilot.retrieval.chunk_store import RetrievedChunk

_MAX_CHARS_PER_PASSAGE = 600

_SYSTEM_PROMPT = (
    "You are a fact-checking judge for a support knowledge base. For each numbered "
    "(claim, passage) pair, decide whether the passage actually supports the claim. "
    "A passage only supports a claim if it directly states or clearly implies it — being "
    "on the same topic is not enough. Respond with JSON only."
)


def _build_prompt(
    question: str, pairs: list[tuple[Statement, CitedChunk]], chunk_by_id: dict[str, RetrievedChunk]
) -> str:
    lines = [f"Question (for context only): {question}", ""]
    for i, (statement, cited) in enumerate(pairs):
        passage = chunk_by_id[cited.chunk_id].text[:_MAX_CHARS_PER_PASSAGE]
        lines.append(f"[{i}] Claim: {statement.text}\nPassage: {passage}")
    lines.append(
        '\nRespond with JSON: {"verdicts": [{"index": 0, "supported": true, "reason": "..."}, ...]}, '
        "with exactly one entry per numbered pair above."
    )
    return "\n\n".join(lines)


def _parse_verdicts(payload: dict, num_pairs: int) -> list[tuple[bool, str]]:
    """Fails closed: any missing or malformed judge entry defaults to unsupported."""
    by_index: dict[int, tuple[bool, str]] = {}
    for entry in payload.get("verdicts", []):
        try:
            idx = int(entry["index"])
            by_index[idx] = (bool(entry["supported"]), str(entry.get("reason", "")))
        except (KeyError, TypeError, ValueError):
            continue
    return [by_index.get(i, (False, "unable to verify")) for i in range(num_pairs)]


def verify_citations(
    client: OpenAI,
    chat_model: str,
    question: str,
    statements: list[Statement],
    chunks: list[RetrievedChunk],
) -> None:
    """Mutates each citation's `supported`/`reason` in place, judging every (statement,
    cited chunk) pair independently in a single batched call."""
    pairs = [(statement, cited) for statement in statements for cited in statement.citations]
    if not pairs:
        return

    chunk_by_id = {c.chunk_id: c for c in chunks}
    response = client.chat.completions.create(
        model=chat_model,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _build_prompt(question, pairs, chunk_by_id)},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=2000,
    )
    try:
        payload = json.loads(response.choices[0].message.content)
    except (json.JSONDecodeError, TypeError):
        # Malformed/truncated judge response — _parse_verdicts already fails closed
        # (unsupported) per pair when the payload is empty, so this degrades safely.
        payload = {}
    verdicts = _parse_verdicts(payload, len(pairs))

    for (_, cited), (supported, reason) in zip(pairs, verdicts):
        cited.supported = supported
        cited.reason = reason

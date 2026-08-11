from copilot.retrieval.chunk_store import RetrievedChunk

_MAX_CHARS_PER_CHUNK = 1200

SYSTEM_PROMPT = (
    "You are a support knowledge assistant. Answer the user's question using ONLY the "
    "numbered context passages provided below. For every factual statement you make, cite "
    'the passage number(s) it came from, e.g. "citations": [1, 2]. If part of the question '
    'is not covered by the context, do not guess or use outside knowledge — list that part '
    'under "unsupported" instead of asserting it. If none of the context answers the '
    'question, set "no_answer" to true and leave "statements" empty.\n\n'
    "Respond with JSON only, in exactly this shape:\n"
    '{"statements": [{"text": "...", "citations": [1, 2]}, ...], '
    '"unsupported": ["..."], "no_answer": false}'
)


def render_chunk_list(chunks: list[RetrievedChunk]) -> tuple[str, dict[int, str]]:
    """Numbers the retrieved chunks [1..N] for the prompt and returns the label -> chunk_id
    mapping used to resolve citations back to real chunks after generation."""
    lines = []
    label_to_chunk_id: dict[int, str] = {}
    for i, chunk in enumerate(chunks, start=1):
        label_to_chunk_id[i] = chunk.chunk_id
        snippet = chunk.text[:_MAX_CHARS_PER_CHUNK]
        lines.append(f"[{i}] {chunk.source_name} > {chunk.heading_path} (updated {chunk.last_updated})\n{snippet}")
    return "\n\n".join(lines), label_to_chunk_id


def build_user_prompt(question: str, chunks: list[RetrievedChunk]) -> tuple[str, dict[int, str]]:
    context, label_to_chunk_id = render_chunk_list(chunks)
    prompt = f"Context passages:\n\n{context}\n\nQuestion: {question}"
    return prompt, label_to_chunk_id

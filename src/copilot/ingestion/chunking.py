import re
from dataclasses import dataclass
from typing import Literal

import tiktoken

from copilot.ingestion.loaders import LoadedDocument
from copilot.ingestion.metadata import DocMetadata

_ENCODING = tiktoken.get_encoding("cl100k_base")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")

Strategy = Literal["heading", "fixed"]


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    strategy: Strategy
    text: str
    heading_path: str
    token_count: int
    metadata: DocMetadata


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def _parse_sections(text: str) -> list[tuple[tuple[str, ...], str]]:
    """Split markdown into (heading_breadcrumb, section_body) pairs by header lines."""
    sections: list[tuple[tuple[str, ...], str]] = []
    stack: list[str] = []
    current_lines: list[str] = []

    def flush() -> None:
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((tuple(stack), body))
        current_lines.clear()

    for line in text.splitlines():
        match = _HEADING_RE.match(line)
        if match:
            flush()
            level = len(match.group(1))
            title = match.group(2).strip()
            stack[:] = stack[: level - 1]
            while len(stack) < level - 1:
                stack.append("")
            stack.append(title)
        else:
            current_lines.append(line)
    flush()
    return sections


def _split_fixed(text: str, chunk_tokens: int, overlap: int) -> list[str]:
    tokens = _ENCODING.encode(text)
    if not tokens:
        return []
    step = max(chunk_tokens - overlap, 1)
    pieces = []
    for start in range(0, len(tokens), step):
        window = tokens[start : start + chunk_tokens]
        pieces.append(_ENCODING.decode(window))
        if start + chunk_tokens >= len(tokens):
            break
    return pieces


def _make_chunk(doc: LoadedDocument, strategy: Strategy, index: int, text: str, heading_path: str) -> Chunk:
    text = text.strip()
    return Chunk(
        chunk_id=f"{doc.metadata.doc_id}::{strategy}::{index}",
        doc_id=doc.metadata.doc_id,
        strategy=strategy,
        text=text,
        heading_path=heading_path,
        token_count=count_tokens(text),
        metadata=doc.metadata,
    )


def chunk_by_heading(doc: LoadedDocument, max_tokens: int) -> list[Chunk]:
    """Recursive heading-based chunking: one chunk per section, oversized sections
    get sub-split by fixed token windows while keeping their heading breadcrumb."""
    chunks: list[Chunk] = []
    index = 0
    for stack, body in _parse_sections(doc.clean_text):
        heading_path = " > ".join(part for part in stack if part) or doc.metadata.source_name
        if count_tokens(body) <= max_tokens:
            chunks.append(_make_chunk(doc, "heading", index, body, heading_path))
            index += 1
        else:
            for piece in _split_fixed(body, max_tokens, overlap=0):
                chunks.append(_make_chunk(doc, "heading", index, piece, heading_path))
                index += 1
    return chunks


def chunk_fixed(doc: LoadedDocument, chunk_tokens: int, overlap: int) -> list[Chunk]:
    """Fixed-size sliding window chunking with token overlap, ignoring structure."""
    pieces = _split_fixed(doc.clean_text, chunk_tokens, overlap)
    return [_make_chunk(doc, "fixed", i, piece, heading_path="") for i, piece in enumerate(pieces)]


def chunk_document(
    doc: LoadedDocument,
    strategies: set[Strategy],
    heading_max_tokens: int,
    fixed_tokens: int,
    fixed_overlap: int,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    if "heading" in strategies:
        chunks.extend(chunk_by_heading(doc, heading_max_tokens))
    if "fixed" in strategies:
        chunks.extend(chunk_fixed(doc, fixed_tokens, fixed_overlap))
    return chunks

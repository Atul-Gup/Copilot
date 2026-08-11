from pathlib import Path

import pytest

from copilot.ingestion.chunking import chunk_by_heading, chunk_document, chunk_fixed, count_tokens
from copilot.ingestion.loaders import load_corpus, load_markdown

SAMPLE_DOC = """---
doc_id: sample-doc
source_name: "Sample Doc"
doc_type: faq
section: "Sample"
last_updated: 2025-01-15
access_level: public
---

# Sample Doc

## First Section

This is the first section. It is short.

## Second Section

This is the second section. It is also short.
"""


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_load_markdown_parses_front_matter(tmp_path):
    path = _write(tmp_path, "sample.md", SAMPLE_DOC)
    doc = load_markdown(path)

    assert doc.metadata.doc_id == "sample-doc"
    assert doc.metadata.doc_type == "faq"
    assert doc.metadata.access_level == "public"
    assert "First Section" in doc.clean_text


def test_load_markdown_requires_front_matter(tmp_path):
    path = _write(tmp_path, "no_front_matter.md", "# Just a heading\n\nsome text")
    with pytest.raises(ValueError):
        load_markdown(path)


def test_load_corpus_finds_all_markdown_files(tmp_path):
    (tmp_path / "sub").mkdir()
    _write(tmp_path, "a.md", SAMPLE_DOC)
    _write(tmp_path / "sub", "b.md", SAMPLE_DOC.replace("sample-doc", "sample-doc-2"))

    docs = load_corpus(tmp_path)

    assert {d.metadata.doc_id for d in docs} == {"sample-doc", "sample-doc-2"}


def test_chunk_by_heading_creates_one_chunk_per_section(tmp_path):
    path = _write(tmp_path, "sample.md", SAMPLE_DOC)
    doc = load_markdown(path)

    chunks = chunk_by_heading(doc, max_tokens=400)

    assert len(chunks) == 2
    assert chunks[0].heading_path == "Sample Doc > First Section"
    assert chunks[1].heading_path == "Sample Doc > Second Section"
    assert all(c.strategy == "heading" for c in chunks)
    assert all(c.doc_id == "sample-doc" for c in chunks)
    assert chunks[0].chunk_id == "sample-doc::heading::0"


def test_chunk_by_heading_splits_oversized_section(tmp_path):
    long_section = " ".join(f"word{i}" for i in range(2000))
    content = SAMPLE_DOC.replace(
        "This is the first section. It is short.",
        long_section,
    )
    path = _write(tmp_path, "sample.md", content)
    doc = load_markdown(path)

    chunks = chunk_by_heading(doc, max_tokens=50)
    first_section_chunks = [c for c in chunks if c.heading_path == "Sample Doc > First Section"]

    assert len(first_section_chunks) > 1
    assert all(c.token_count <= 50 for c in first_section_chunks)


def test_chunk_fixed_has_overlap(tmp_path):
    content = SAMPLE_DOC.replace(
        "This is the first section. It is short.",
        " ".join(f"word{i}" for i in range(500)),
    )
    path = _write(tmp_path, "sample.md", content)
    doc = load_markdown(path)

    chunks = chunk_fixed(doc, chunk_tokens=100, overlap=20)

    assert len(chunks) > 1
    assert all(c.strategy == "fixed" for c in chunks)
    # consecutive chunks should share overlapping text near the boundary
    assert chunks[0].text[-30:].split()[-3] in chunks[1].text


def test_chunk_document_combines_strategies(tmp_path):
    path = _write(tmp_path, "sample.md", SAMPLE_DOC)
    doc = load_markdown(path)

    chunks = chunk_document(
        doc,
        strategies={"heading", "fixed"},
        heading_max_tokens=400,
        fixed_tokens=400,
        fixed_overlap=50,
    )

    strategies_seen = {c.strategy for c in chunks}
    assert strategies_seen == {"heading", "fixed"}
    assert all(c.doc_id == "sample-doc" for c in chunks)


def test_count_tokens_nonzero():
    assert count_tokens("hello world") > 0

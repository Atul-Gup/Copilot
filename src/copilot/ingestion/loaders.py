from dataclasses import dataclass
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from pypdf import PdfReader

from copilot.ingestion.metadata import DocMetadata

SUPPORTED_EXTENSIONS = {".md", ".html", ".htm", ".txt", ".pdf"}


@dataclass
class LoadedDocument:
    metadata: DocMetadata
    raw_text: str
    clean_text: str


def _split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        raise ValueError("Markdown document is missing YAML front matter")
    _, front_matter_raw, body = text.split("---", 2)
    return yaml.safe_load(front_matter_raw), body


def _load_sidecar_metadata(path: Path) -> DocMetadata:
    meta_path = path.with_suffix(".meta.yaml")
    if not meta_path.exists():
        raise FileNotFoundError(
            f"{path.name} has no YAML front matter and no sidecar metadata file "
            f"found at {meta_path.name}"
        )
    return DocMetadata(**yaml.safe_load(meta_path.read_text(encoding="utf-8")))


def load_markdown(path: Path) -> LoadedDocument:
    raw_text = path.read_text(encoding="utf-8")
    front_matter, body = _split_front_matter(raw_text)
    metadata = DocMetadata(**front_matter)
    return LoadedDocument(metadata=metadata, raw_text=raw_text, clean_text=body.strip())


def load_html(path: Path) -> LoadedDocument:
    raw_text = path.read_text(encoding="utf-8")
    metadata = _load_sidecar_metadata(path)
    soup = BeautifulSoup(raw_text, "html.parser")
    for level in range(1, 7):
        for tag in soup.find_all(f"h{level}"):
            tag.string = f"{'#' * level} {tag.get_text(strip=True)}"
    clean_lines = [line.strip() for line in soup.get_text(separator="\n").splitlines() if line.strip()]
    return LoadedDocument(metadata=metadata, raw_text=raw_text, clean_text="\n\n".join(clean_lines))


def load_text(path: Path) -> LoadedDocument:
    raw_text = path.read_text(encoding="utf-8")
    metadata = _load_sidecar_metadata(path)
    return LoadedDocument(metadata=metadata, raw_text=raw_text, clean_text=raw_text.strip())


def load_pdf(path: Path) -> LoadedDocument:
    metadata = _load_sidecar_metadata(path)
    reader = PdfReader(str(path))
    pages = [f"[page {i}]\n{(page.extract_text() or '').strip()}" for i, page in enumerate(reader.pages, start=1)]
    clean_text = "\n\n".join(pages)
    return LoadedDocument(metadata=metadata, raw_text=clean_text, clean_text=clean_text)


def load_document(path: Path) -> LoadedDocument:
    suffix = path.suffix.lower()
    if suffix == ".md":
        return load_markdown(path)
    if suffix in (".html", ".htm"):
        return load_html(path)
    if suffix == ".txt":
        return load_text(path)
    if suffix == ".pdf":
        return load_pdf(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def load_corpus(raw_dir: Path) -> list[LoadedDocument]:
    paths = sorted(p for p in raw_dir.rglob("*") if p.suffix.lower() in SUPPORTED_EXTENSIONS)
    return [load_document(path) for path in paths]

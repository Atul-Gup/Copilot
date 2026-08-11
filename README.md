# Support Knowledge Copilot with Verified Citations

A support knowledge assistant that answers questions from internal documentation using
hybrid (dense + sparse) retrieval, generates grounded answers with citations, and verifies
that every citation actually supports the claim it's attached to.

## Status

- [x] Phase 1 — Corpus + metadata schema
- [x] Phase 2 — Ingestion, chunking, dual indexes (dense + BM25)
- [x] Phase 3 — Hybrid retrieval (RRF fusion + LLM reranking)
- [x] Phase 4 — Grounded generation + citation verification + confidence scoring
- [x] Phase 5a — Evaluation suite (golden set + metrics + report)
- [x] Phase 5b — Streamlit dashboard
- [ ] Phase 6 — Polish (walkthrough, case study)

## Run the dashboard

```bash
streamlit run ui/app.py
```

Two tabs: **Ask** (question box, retrieval mode/rerank/internal-docs controls, rendered
answer with per-citation verified/unsupported badges and the confidence breakdown, plus an
optional dense-vs-hybrid retrieval comparison side by side) and **Evaluation Report** (chart
+ tables read from `reports/eval_results.json` — run `python scripts/eval.py` first if it
doesn't exist yet).

## Run the evaluation suite

```bash
python scripts/eval.py --strategy hybrid
python scripts/eval.py --strategy hybrid --limit 10   # fast smoke test
```

Runs a 58-question hand-written golden set (`eval_sets/golden_qa.yaml`) two ways: a cheap
retrieval-only comparison across dense/sparse/hybrid strategies (no chat completions), and
the full generation + citation-verification pipeline for the requested strategy, judged by
a batched LLM-as-judge. Writes `reports/eval_report.md` (headline comparison, aggregate
metrics, per-question detail table) and `reports/eval_results.json` (same data, structured,
for the dashboard's chart/table).

## Ask a question

```bash
python scripts/ask.py "What is the API rate limit?"
python scripts/ask.py "Does Nimbus support SSO with Okta?"
python scripts/ask.py "How do I generate an API key?" --include-internal
```

Retrieves via `hybrid_search`, generates an answer strictly from the retrieved context with
inline `[n]` citations, independently verifies each citation against the chunk it's
attached to, and returns a confidence score broken down into citation support rate,
retrieval strength, and completeness. Low-confidence retrieval short-circuits into a
"couldn't find this" response with the closest matching sections instead of guessing.

## Search the indexes

```bash
python scripts/search.py "What is the API rate limit?"
python scripts/search.py "how do I generate an API key" --mode dense
python scripts/search.py "how do I generate an API key" --mode sparse
python scripts/search.py "internal escalation checklist" --include-internal
```

Runs dense (Chroma) + sparse (BM25) retrieval, fuses with Reciprocal Rank Fusion, then
reranks the top candidates with GPT-4o-mini. `access_level: internal` documents are
excluded by default on both the dense (`where` filter) and sparse (post-filter) paths.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e ".[dev]"
copy .env.example .env        # then fill in OPENAI_API_KEY
```

## Ingest the corpus

```bash
python scripts/ingest.py --source data/raw --rebuild
```

This parses every document under `data/raw/`, chunks it two ways (heading-based and
fixed-size-with-overlap), embeds every chunk with `text-embedding-3-small`, upserts them
into a persistent Chroma collection, and builds a matching BM25 index — both keyed by the
same `chunk_id`s so later fusion/reranking has a clean 1:1 mapping between the dense and
sparse result sets.

## Run tests

```bash
pytest tests/
```

## Project layout

```
data/raw/            synthetic support corpus (markdown, YAML front-matter metadata)
data/processed/      generated: chunks.jsonl, chroma/, bm25_index.pkl (gitignored)
src/copilot/         ingestion, retrieval, generation, eval, api modules
scripts/             CLI entry points (ingest.py, eval.py, ...)
ui/                  Streamlit dashboard
eval_sets/           golden Q&A sets for evaluation
tests/               unit tests
```

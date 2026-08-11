import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st

from copilot.config import settings
from copilot.generation.answer import answer_question
from copilot.retrieval.chunk_store import RetrievedChunk
from copilot.retrieval.pipeline import RetrievalContext, dense_only_search, hybrid_search, sparse_only_search

_REPORT_MD_PATH = Path(__file__).resolve().parent.parent / "reports" / "eval_report.md"
_REPORT_JSON_PATH = Path(__file__).resolve().parent.parent / "reports" / "eval_results.json"

st.set_page_config(page_title="Support Knowledge Copilot", layout="wide")


@st.cache_resource
def get_context() -> RetrievalContext:
    return RetrievalContext(settings)


def render_chunk_row(chunk: RetrievedChunk) -> None:
    scores = []
    if chunk.dense_similarity is not None:
        scores.append(f"dense={chunk.dense_similarity:.3f}")
    if chunk.sparse_score is not None:
        scores.append(f"sparse={chunk.sparse_score:.3f}")
    if chunk.rrf_score is not None:
        scores.append(f"rrf={chunk.rrf_score:.4f}")
    if chunk.rerank_score is not None:
        scores.append(f"rerank={chunk.rerank_score:.3f}")

    st.markdown(f"**{chunk.source_name}** ({chunk.access_level}, updated {chunk.last_updated}) — {chunk.heading_path}")
    st.caption(" · ".join(scores) if scores else "no scores")
    with st.expander("Show text"):
        st.text(chunk.text)


def render_answer_result(result) -> None:
    if result.no_answer:
        st.warning("I could not find this in the docs.")
        st.subheader("Closest matching sections")
        for chunk in result.retrieved_chunks[:5]:
            render_chunk_row(chunk)
        st.metric("Confidence", f"{result.confidence:.2f}")
        return

    st.subheader("Answer")
    st.write(result.answer)

    st.subheader("Citations")
    chunk_by_id = {c.chunk_id: c for c in result.retrieved_chunks}
    seen: set[str] = set()
    for statement in result.statements:
        for cited in statement.citations:
            if cited.chunk_id in seen:
                continue
            seen.add(cited.chunk_id)
            chunk = chunk_by_id.get(cited.chunk_id)
            badge = "✅ Verified" if cited.supported else "❌ Not supported"
            label = f"{chunk.source_name} > {chunk.heading_path}" if chunk else cited.chunk_id
            st.markdown(f"**[{cited.label}] {badge}** — {label}")
            if cited.reason:
                st.caption(cited.reason)

    if result.unsupported:
        st.subheader("What I could not verify")
        for item in result.unsupported:
            st.markdown(f"- {item}")

    st.subheader("Confidence")
    breakdown = result.confidence_breakdown
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Overall", f"{result.confidence:.2f}")
    col2.metric("Citation support", f"{breakdown.get('citation_support_rate', 0):.2f}")
    col3.metric("Retrieval score", f"{breakdown.get('retrieval_score', 0):.2f}")
    col4.metric("Completeness", f"{breakdown.get('completeness', 0):.2f}")

    with st.expander(f"Retrieved chunks ({len(result.retrieved_chunks)})"):
        for chunk in result.retrieved_chunks:
            render_chunk_row(chunk)


def render_ask_tab(ctx: RetrievalContext) -> None:
    st.sidebar.header("Retrieval settings")
    mode = st.sidebar.radio("Mode", ["hybrid", "dense", "sparse"], index=0)
    use_rerank = st.sidebar.checkbox("Use LLM reranking (hybrid only)", value=True)
    include_internal = st.sidebar.checkbox("Include internal-only docs", value=False)
    top_k = st.sidebar.slider("Top-k", min_value=1, max_value=10, value=settings.final_k)
    compare = st.sidebar.checkbox("Compare dense-only vs. hybrid retrieval")

    question = st.text_input("Ask a question", placeholder="e.g. What is the API rate limit?")
    ask_clicked = st.button("Ask", type="primary")

    if ask_clicked and question:
        with st.spinner("Thinking..."):
            if mode == "hybrid":
                result = answer_question(ctx, question, include_internal=include_internal, use_rerank=use_rerank)
                render_answer_result(result)
            elif mode == "dense":
                st.subheader("Retrieved chunks (dense only — no generation in this mode)")
                for chunk in dense_only_search(ctx, question, k=top_k, include_internal=include_internal):
                    render_chunk_row(chunk)
            else:
                st.subheader("Retrieved chunks (sparse only — no generation in this mode)")
                for chunk in sparse_only_search(ctx, question, k=top_k, include_internal=include_internal):
                    render_chunk_row(chunk)

        if compare:
            st.divider()
            st.subheader("Dense vs. hybrid retrieval comparison")
            col_dense, col_hybrid = st.columns(2)
            with col_dense:
                st.markdown("### Dense only")
                for chunk in dense_only_search(ctx, question, k=top_k, include_internal=include_internal):
                    render_chunk_row(chunk)
            with col_hybrid:
                st.markdown("### Hybrid (RRF + rerank)")
                for chunk in hybrid_search(ctx, question, final_k=top_k, use_rerank=True, include_internal=include_internal):
                    render_chunk_row(chunk)


def render_eval_tab() -> None:
    if not _REPORT_JSON_PATH.exists():
        st.info("No evaluation report yet. Run `python scripts/eval.py` first.")
        return

    data = json.loads(_REPORT_JSON_PATH.read_text(encoding="utf-8"))
    retrieval_comparison = data["retrieval_comparison"]
    aggregate_metrics = data["aggregate_metrics"]
    results = data["results"]

    st.caption(f"Strategy: {data['strategy']} · Golden set size: {data['golden_set_size']}")

    st.subheader("Retrieval strategy comparison (hit rate)")
    chart_data = {name: info["overall"] for name, info in retrieval_comparison.items() if info["overall"] is not None}
    st.bar_chart(chart_data)

    overall = aggregate_metrics["overall"]
    st.subheader(f"Full pipeline metrics (strategy={data['strategy']})")
    col1, col2, col3 = st.columns(3)
    col1.metric("Answer correctness", f"{(overall['answer_correctness_rate'] or 0) * 100:.1f}%")
    col2.metric("Citation support", f"{(overall['citation_support_rate'] or 0) * 100:.1f}%")
    col3.metric("Retrieval hit rate", f"{(overall['retrieval_hit_rate'] or 0) * 100:.1f}%")
    col4, col5 = st.columns(2)
    col4.metric("Correct refusal rate", f"{(overall['correct_refusal_rate'] or 0) * 100:.1f}%")
    col5.metric("False refusal rate", f"{(overall['false_refusal_rate'] or 0) * 100:.1f}%")

    st.subheader("Per-question detail")
    categories = sorted({r["category"] for r in results})
    selected = st.multiselect("Filter by category", categories, default=categories)
    filtered = [r for r in results if r["category"] in selected]
    st.dataframe(filtered, width="stretch")

    with st.expander("Full markdown report"):
        st.markdown(_REPORT_MD_PATH.read_text(encoding="utf-8"))


def main() -> None:
    ctx = get_context()
    st.title("Support Knowledge Copilot")
    tab_ask, tab_eval = st.tabs(["Ask", "Evaluation Report"])
    with tab_ask:
        render_ask_tab(ctx)
    with tab_eval:
        render_eval_tab()


if __name__ == "__main__":
    main()

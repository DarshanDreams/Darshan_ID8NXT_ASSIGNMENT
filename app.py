"""Streamlit interface for the local Grounded or Not checker."""

from __future__ import annotations

import json
from html import escape
from typing import Any

from checker import check_answer

SAMPLE_REFERENCE = """Customers may return unopened items within 30 calendar days of purchase.
The customer pays return shipping. Refunds are issued to the original payment method.
Opened electronics cannot be returned. Support is available Monday through Friday."""
SAMPLE_ANSWER = """Customers may return unopened items within 60 calendar days of purchase.
The customer pays return shipping. Refunds are guaranteed within 3 business days."""
VERDICTS = ("SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED")
COLORS = {
    "SUPPORTED": ("#e8f5ec", "#207245", "#b7dfc4"),
    "PARTIALLY_SUPPORTED": ("#fff7df", "#8a6200", "#efd78a"),
    "UNSUPPORTED": ("#f1f3f5", "#56616d", "#d5dbe0"),
    "CONTRADICTED": ("#fdecec", "#a12d32", "#f0b9bc"),
}


def evaluate_inputs(reference: str, answer: str) -> list[dict[str, Any]]:
    """Validate inputs and adapt the existing checker results for the UI."""
    if not reference.strip():
        raise ValueError("Paste a reference document before checking.")
    if not answer.strip():
        raise ValueError("Paste an AI-generated answer before checking.")
    return [result.to_dict() for result in check_answer(reference, answer)]


def summarize(results: list[dict[str, Any]]) -> dict[str, int]:
    summary = {"total": len(results)}
    summary.update({verdict.lower(): sum(r["verdict"] == verdict for r in results) for verdict in VERDICTS})
    return summary


def _render_result_card(st: Any, result: dict[str, Any], index: int) -> None:
    verdict = result["verdict"]
    background, foreground, border = COLORS.get(verdict, COLORS["UNSUPPORTED"])
    claim = escape(result["claim"])
    evidence = escape(result["evidence"] or "No matching evidence found.")
    explanation = escape(result["explanation"])
    st.markdown(
        f"""<section style="background:{background};border:1px solid {border};border-radius:12px;padding:18px 20px;margin:12px 0">
        <div style="font-size:.78rem;letter-spacing:.05em;font-weight:700;color:{foreground}">CLAIM {index} · {escape(verdict)}</div>
        <p style="font-size:1.02rem;font-weight:600;margin:10px 0 14px;color:#17212b">{claim}</p>
        <div style="color:#26323d"><strong>Evidence</strong><br>{evidence}</div>
        <div style="color:#26323d;margin-top:10px"><strong>Why</strong><br>{explanation}</div>
        </section>""",
        unsafe_allow_html=True,
    )


def main() -> None:
    # Import only for the web entry point, so checker helpers stay importable in
    # the CLI/test environment even when Streamlit has not been installed yet.
    import streamlit as st

    st.set_page_config(page_title="Grounded or Not", page_icon="✓", layout="wide")
    st.markdown(
        """<style>
        .block-container {max-width: 1120px; padding-top: 2.2rem; padding-bottom: 3rem;}
        .hero {padding: 1.5rem 1.7rem; border: 1px solid #dce4eb; border-radius: 16px;
               background: linear-gradient(120deg,#f7fafc,#eef5f8); margin-bottom: 1.4rem;}
        .hero h1 {margin: 0 0 .35rem; color: #162536; font-size: 2.2rem;}
        .hero p {margin: 0; color: #526170; font-size: 1.04rem;}
        div.stButton > button[kind="primaryFormSubmit"] {background:#176b65;border-color:#176b65;}
        </style>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<header class="hero"><h1>Grounded or Not</h1><p>An explainable, deterministic checker that evaluates whether AI-generated claims are supported by a reference document.</p></header>',
        unsafe_allow_html=True,
    )
    st.caption("This app checks your text directly without external AI/API calls. Submitted text is processed in the active session and not saved to persistent storage.")

    def load_sample() -> None:
        st.session_state["reference_text"] = SAMPLE_REFERENCE
        st.session_state["answer_text"] = SAMPLE_ANSWER
        st.session_state.pop("grounding_results", None)
        st.session_state.pop("input_error", None)

    st.button("Load sample demo", on_click=load_sample, help="Fill both fields with a realistic policy example.")

    with st.form("grounding_form"):
        left, right = st.columns(2, gap="large")
        with left:
            st.subheader("Reference document")
            reference = st.text_area(
                "Paste the policy or reference text",
                key="reference_text",
                height=280,
                placeholder="Example: Customers may return unopened items within 30 days. Return shipping is paid by the customer.",
                label_visibility="collapsed",
            )
        with right:
            st.subheader("AI-generated answer")
            answer = st.text_area(
                "Paste the answer to check",
                key="answer_text",
                height=280,
                placeholder="Example: Customers can return unopened items within 30 days, and return shipping is free.",
                label_visibility="collapsed",
            )
        submitted = st.form_submit_button("Check Grounding", type="primary", use_container_width=True)

    if submitted:
        try:
            st.session_state["grounding_results"] = evaluate_inputs(reference, answer)
            st.session_state.pop("input_error", None)
        except ValueError as exc:
            st.session_state["input_error"] = str(exc)
            st.session_state.pop("grounding_results", None)
        except Exception:
            # Keep implementation details and local paths out of the browser.
            st.session_state["input_error"] = "The checker could not complete this request. Please review the text and try again."
            st.session_state.pop("grounding_results", None)

    if st.session_state.get("input_error"):
        st.error(st.session_state["input_error"])

    results = st.session_state.get("grounding_results")
    if results is not None:
        st.divider()
        st.header("Grounding results")
        summary = summarize(results)
        metrics = st.columns(5)
        for column, label, key in zip(
            metrics,
            ("Total claims", "Supported", "Partially supported", "Unsupported", "Contradicted"),
            ("total", "supported", "partially_supported", "unsupported", "contradicted"),
        ):
            column.metric(label, summary[key])

        for index, result in enumerate(results, 1):
            _render_result_card(st, result, index)

        json_text = json.dumps(results, indent=2, ensure_ascii=False)
        with st.expander("View complete JSON response", expanded=False):
            st.code(json_text, language="json", line_numbers=False)
            st.download_button(
                "Download JSON",
                data=json_text,
                file_name="grounding-results.json",
                mime="application/json",
                use_container_width=True,
            )

    st.markdown("---")
    st.caption("Deterministic text matching is transparent and repeatable, but it can miss paraphrases or misread complex claims. Review evidence and explanations before relying on a verdict.")


if __name__ == "__main__":
    main()

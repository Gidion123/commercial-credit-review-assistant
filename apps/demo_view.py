"""Short paths into the normal case workflow. No fixture answers in the UI."""

import os
import streamlit as st
from credit_review.workflow import reader
from credit_review.inference import interpreter

PREVIEW = os.getenv("REVIEW_PROFILE") == "demo"


def available():
    """List registered public cases that have a local PDF."""
    return [k for k in sorted(reader.PUBLIC) if reader.path(k).is_file()]


def select_case(code):
    """Request a fresh draft. The review screen checks for unsaved edits first."""
    st.session_state.desk_page = "Case review"
    st.session_state.wf_selected = code
    st.session_state.restart_key = code


def render():
    """Offer short paths to the most instructive review cases."""
    public = available()
    st.html(
        '<div class="cover"><small>Analyst walkthrough</small><h2>Which case needs a closer look?</h2><div class="sub">Choose a review. Each case opens at its original assumptions.</div></div>'
    )
    st.caption("Opening a case replaces your current draft. Download any work you need first.")
    st.subheader("Start with a signed facility")
    for key, title, body in [
        (
            "ND-1",
            "A rate reset",
            "Check the cash available for debt service. Compare a 48 bp increase with 50 bp and explain which finding changes.",
        ),
        (
            "MP-1",
            "Two lenders, one borrower",
            "Begin with Delta Bank. Determine which signed minimum applies to Meranti Packaging.",
        ),
        (
            "MP-2",
            "A second agreement",
            "Switch to Lake Bank. Explain why the same cash flow can lead to a different follow-up.",
        ),
        (
            "SC-1",
            "A scope mismatch",
            "Decide whether a consolidated statement supports a standalone covenant test.",
        ),
    ]:
        launch(key, title, body)
    st.subheader("Check a public filing")
    for k, title, body in [
        (
            "SSIA",
            "Trace two bank balances",
            "Compare the current and non-current sections on page 12. Inspect the maturity table on page 150.",
        ),
        (
            "CTRA",
            "Earnings and cash diverge",
            "Compare the income statement with operating cash flow. Decide which documents to request next.",
        ),
        (
            "CMNP",
            "A hard-to-read header",
            "Inspect the spaced year digits on page 6. Explain why a missing bank balance stays unknown.",
        ),
    ]:
        if k in public:
            launch(k, title, body)
        else:
            st.caption(f"{k} · {title} · PDF unavailable locally")
    if len(public) < len(reader.PUBLIC):
        st.caption(
            "For public cases, restore the registered PDFs using the setup instructions. Each file is verified when opened."
        )
    st.caption(
        "After the walkthrough, use AI evaluation to inspect the blind results and wrong or withheld answers."
    )


def launch(k, title, description):
    """Render a case description and its launch button."""
    with st.container(border=True):
        a, b = st.columns([3, 1], vertical_alignment="center")
        a.markdown(f"**{title}**")
        a.caption(description)
        b.button("Open " + k, key="start_" + k, on_click=select_case, args=(k,), width="stretch")


def status():
    """Show local filing availability and the active inference profile."""
    count = len(available())
    label = "Local AI on demand" if not PREVIEW and interpreter() else "Deterministic review"
    st.caption(f"{label} · {count} public PDFs available")

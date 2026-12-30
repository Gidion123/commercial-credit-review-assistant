"""Document evidence is intentionally separate from the synthetic calculator."""

import json
from decimal import Decimal
from time import perf_counter
import streamlit as st
from review_controls import METHODS, reading_method

from credit_review.filings.pages import CATALOG, inspect_filing, preview
from credit_review.filings.clauses import choose
from credit_review.filings.context import METRICS, caution, citation, evidence_note
from credit_review.filings.verification import check_term
from credit_review.inference import interpreter
from credit_review.service import ROOT


@st.cache_data(max_entries=24, show_spinner=False)
def page_image(code, digest, term, whole):
    """Render the page used to support the selected disclosure."""
    return preview(code, term, whole)


def reset_if_changed(key):
    """Discard stale evidence when the analyst changes inputs."""
    if st.session_state.get("doc_key") != key:
        st.session_state.pop("doc_result", None)
        st.session_state.doc_key = key


def render(model):
    """Locate a public covenant and inspect the proposed reading."""
    a, b = st.columns([1, 2.35], gap="large")
    with a:
        st.markdown('<div class="eyebrow">Public filing</div>', unsafe_allow_html=True)
        code = st.selectbox(
            "Issuer and period",
            list(CATALOG),
            format_func=lambda k: CATALOG[k]["issuer"] + " · " + CATALOG[k]["date"],
            key="filing_code",
        )
        meta = CATALOG[code]
        t = perf_counter()
        try:
            n, terms = inspect_filing(code)
        except (OSError, ValueError):
            reset_if_changed(None)
            st.link_button("Open original PDF", meta["url"])
            with b:
                st.warning("Local PDF missing or changed. Extraction is paused for this filing.")
                st.write(
                    "Restore the reviewed snapshot from the project root. If the local copy differs, keep it separate for manual review."
                )
                st.code("python scripts/fetch_filings.py " + code, language="bash")
            return
        elapsed = (perf_counter() - t) * 1000
        st.caption(
            f"{n} pages · {len(terms)} supported terms · {meta['edition']} · Snapshot verified"
        )
        pairs = list(dict.fromkeys((x.bank, x.party) for x in terms))
        if not pairs:
            reset_if_changed(None)
            st.warning("No supported sections. Review the source manually.")
            return
        bank, party = st.selectbox(
            "Lender and borrower", pairs, format_func=lambda z: " · ".join(z), key="section_" + code
        )
        choices = [x.metric for x in terms if (x.bank, x.party) == (bank, party)]
        metrics = sorted(METRICS, key=lambda x: (x not in choices, list(METRICS).index(x)))
        metric = st.selectbox(
            "Covenant",
            metrics,
            format_func=lambda m: m + " · " + METRICS[m],
            key=f"metric_{code}_{party}_{bank}",
        )
        f = choose(terms, bank, party, metric)
        version = reading_method("doc_prompt", "E7", filing=True)
        st.caption(f"Reading method / {METHODS[version]}")
        reset_if_changed((code, meta["sha256"], bank, party, metric, version))
        available = bool(interpreter())
        start = st.button(
            "Verify disclosed term",
            type="primary",
            width="stretch",
            disabled=not available or f is None,
        )
        if not available:
            st.caption("Local worker unavailable. See the model setup in the README.")
        st.caption("Only a clause and its page reference go to the offline model.")
        with st.expander("Document details"):
            st.text(meta["issuer"] + " · " + meta["date"])
            st.caption(
                f"{code} · {meta['layout']} profile · {elapsed:.0f} ms to read or load cached index and check digest"
            )
            st.code(meta["sha256"], language=None)
            st.caption(
                "The PDF text layer is used. Image-only pages and unrecognized headings need inspection."
            )
    with b:
        st.markdown(
            f'<div class="eyebrow">{bank} &nbsp; / &nbsp; {party} · {meta["date"]}</div>',
            unsafe_allow_html=True,
        )
        st.subheader(meta["issuer"])
        if not f:
            st.warning("No unique supported clause for this selection. Check the source manually.")
            st.write(
                "A related adjusted ratio or a different lender cannot substitute for this term. The absence of a match does not rule out an obligation."
            )
            st.link_button("Open original PDF", meta["url"])
            return
        label = "Minimum" if f.op == ">=" else "Maximum"
        st.markdown(
            f'<div class="metrics"><div><small>Disclosed test</small><strong>{f.metric}</strong></div><div><small>{label}</small><strong>{Decimal(f.value):.2f}×</strong></div><div><small>PDF page</small><strong>{f.page} / {n}</strong></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown("**Extracted text**")
        st.text(f.phrase)
        if start:
            with st.spinner("Reading the extracted clause locally…", show_time=True):
                st.session_state.doc_result = check_term(model(), f, version)
        answer = st.session_state.get("doc_result")
        method = "PDF text parser only"
        if answer:
            if answer["status"] == "unavailable":
                method += " · Local model unavailable"
                st.warning("Model unavailable. Source extraction only.")
            else:
                ok = answer["status"] == "matched"
                method += f" · {version} {answer['status']} · {answer['ms']} ms"
                if ok:
                    st.success(
                        f"Reading matched the page, operator and limit · {answer['ms'] / 1000:.2f} s generation"
                    )
                else:
                    st.warning(
                        "Reading rejected. The proposed fields do not match. Check the highlighted source."
                    )
                with st.expander("PDF model trace"):
                    st.code(answer["response"], language="json")
                    st.caption(
                        f"{version} · {answer['inputs']} input / {answer['outputs']} output tokens · {answer['total_ms'] / 1000:.2f} s worker · {'cold' if answer['cold'] else 'warm'}"
                    )
                    st.caption(
                        "The page reference was supplied. This tests interpretation of the extracted clause."
                    )
        else:
            st.caption(
                "Source extraction only · Run the local check to compare the model’s reading."
            )
        st.markdown("**Source evidence**")
        whole = st.toggle("Show full page", key="full_pdf")
        try:
            image, boxes = page_image(code, meta["sha256"], f, whole)
            st.image(image, width="stretch")
            if not boxes:
                st.caption("No unique text location. Inspect the full page.")
        except (ValueError, OSError):
            st.warning("Preview unavailable. Open the original filing to verify this clause.")
        st.info("Reviewer note · " + caution(code, f))
        col1, col2 = st.columns(2)
        col1.link_button(f"Open PDF · page {f.page}", citation(code, f), width="stretch")
        col2.download_button(
            "Download evidence note",
            evidence_note(code, f, method),
            file_name=f"{code}-p{f.page}-evidence.txt",
            mime="text/plain",
            width="stretch",
        )
        st.caption(
            "Public disclosure only · No compliance assessment · Independent of the synthetic review desk"
        )


def benchmark():
    """Display the recorded clause retrieval and verification results."""
    s = json.loads((ROOT / "reports/filings/scorecard.json").read_text())
    st.subheader("Public PDF experiment")
    st.write(
        f"{s['documents']} filings · {s['pages']} pages · {s['positive']} supported questions · {s['held']} of {s['controls']} unsupported selections withheld"
    )
    st.table(
        [
            {
                "Prompt": mode,
                "Exact extractions": f"{v['exact']} / {v['n']}",
                "Rejected": v["rejected"],
                "Generation p50 (s)": v["p50_ms"] / 1000,
                "Generation p95 (s)": v["p95_ms"] / 1000,
            }
            for mode, v in s["models"].items()
        ]
    )
    st.caption(
        "Page keywords found 34 of 38 pages first. Reading by lender and borrower located all 38 supported terms. E7 was revised after inspecting errors. These questions share pages and reviewed layouts. They do not measure accuracy on arbitrary PDFs."
    )

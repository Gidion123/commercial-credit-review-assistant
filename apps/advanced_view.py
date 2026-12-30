"""Live review of financial statements and facility-specific evidence."""

from decimal import Decimal
import json
import subprocess
from time import perf_counter

import streamlit as st
from credit_review.service import ROOT
from credit_review.layout.catalog import highlight
from credit_review.advanced.review import (
    FIELDS,
    METRICS,
    SCOPES,
    SOURCES,
    TASKS,
    verified,
    statement,
    note,
)
from scope_view import worker
import scan_view
import automatic_view


def benchmark():
    """Summarize statement and credit note tests independently."""
    automatic_view.benchmark()
    scan_view.benchmark()
    st.subheader("Can we verify both periods in a financial statement?")
    totals = json.loads((ROOT / "reports/advanced/scorecard.json").read_text())["blind"]
    st.caption(
        "First locked test · 5 issuers · 14 pages · 25 amount pairs and 59 absent fields. All methods used the same supplied statement pages."
    )
    st.table(
        [
            {
                "Method": title,
                "Exact / 25": r["exact"],
                "Wrong": r["wrong"],
                "Held": r["held"],
                "False returns / 59": r["unsupported"],
            }
            for k, title in [
                ("native", "v1.6 boxes + row decoder"),
                ("second", "Tesseract · line cleanup"),
                ("TATR", "Tesseract + Table Transformer"),
                ("routed", "Native + visual checks"),
            ]
            for r in [totals["statement"][k]]
        ]
    )
    st.caption(
        "The initial reader misread scanned equity and a split liability label. After repair, replay reached 24/25. Three further issuers yielded 10/15, including five holds on a three-period schedule. Removing the text layer in simulation reduced this to 2/15. Loan-note retrieval tied v1.6 at 11/12."
    )


def link(code, n):
    """Link the selection to its original PDF page."""
    st.markdown(f"[Open original · PDF p. {n}]({SOURCES[code]['url']}#page={n})")


def download(payload, name):
    """Offer the reviewed evidence for download."""
    st.download_button(
        "Download review evidence",
        json.dumps(payload, ensure_ascii=False, indent=2),
        name + ".json",
        "application/json",
        on_click="ignore",
    )


def money(x):
    """Format a reported amount in its original scale."""
    return format(Decimal(x), ",f")


def statements():
    """Show paired financial rows and any unresolved checks."""
    st.subheader("Reconcile two reporting periods")
    st.caption(
        "Table Transformer locates rows and columns. Tesseract reads pixels. Confirm highlighted amounts in the original before using any calculation."
    )

    def label(k):
        """Label the selected statement example."""
        return k + " · " + SCOPES[k]["periods"][0] + (" · scanned" if k == "MERK" else "")

    code = st.selectbox(
        "Statement filing", ["MERK", *(k for k in SCOPES if k != "MERK")], format_func=label
    )
    meta = SCOPES[code]
    periods = meta["periods"]
    st.caption(
        "Supplied pages "
        + " / ".join(map(str, meta["pages"]))
        + "   ·   "
        + meta["unit"]
        + "   ·   "
        + " and ".join(periods)
    )
    raw = verified(code)
    if st.button("Read statement pages", type="primary"):
        st.session_state.pop("statement_review", None)
        with st.spinner("Running the local table model and checking amounts…"):
            st.session_state.statement_review = statement(code)
    result = st.session_state.get("statement_review")
    if not result or result["doc"] != code:
        st.info(
            "Start with MERK for a real image-only filing. Try TSPC for an incomplete row or OMRE for three reporting dates."
        )
        return
    hits = result["evidence"]
    if result["identity"] == "extra period":
        st.warning(
            "Three reporting dates detected in the source register. Two-column extraction held. Confirm the correct periods manually."
        )
        for n in meta["pages"]:
            link(code, n)
        return
    if result["identity"] == "balanced":
        st.markdown("**Assets equal liabilities plus equity in both periods.**")
    else:
        st.warning("Statement check incomplete or inconsistent. Verify the source totals.")
    if not result["ratios"]:
        st.warning("Current ratio withheld. One or more rows need manual verification.")
    st.caption(
        f"{len(hits)} of 5 rows available · {meta['unit']} · {result['ms'] / 1000:.2f} s local processing"
    )
    st.table(
        [
            {
                "Row": FIELDS[k],
                **{
                    date: money(hits[k]["values"][j]) if k in hits else "Held"
                    for j, date in enumerate(periods)
                },
                "PDF page": str(hits[k]["page"]) if k in hits else "—",
            }
            for k in METRICS
        ]
    )
    if result["ratios"]:
        st.markdown(
            "**Indicative current ratio**  "
            + "   ·   ".join(f"{p}   {v}×" for p, v in zip(periods, result["ratios"]))
        )
        st.caption(
            "Current assets divided by current liabilities. The agreement may require different entities or adjustments. No covenant conclusion."
        )
    if hits:
        row = st.selectbox(
            "Verify a statement row", list(hits), format_func=FIELDS.get, key="verify_" + code
        )
        v = hits[row]
        st.image(highlight(raw, v["page"], [v["bounds"], *v["boxes"]]), width="stretch")
        method = {
            "second + TATR": "Tesseract + Table Transformer",
            "TATR + repeated OCR": "Table Transformer + repeated OCR",
            "native": "PDF text",
        }.get(v["method"], v["method"])
        st.caption(
            method
            + (
                " · native and OCR agree"
                if v.get("agreement")
                else " · manual confirmation required"
            )
        )
        link(code, v["page"])
        if v["regions"]:
            with st.expander("Inspect predicted table columns"):
                st.caption(
                    "The two vertical outlines are predicted amount columns. The horizontal outline marks the selected source row. Verify the headings and dates."
                )
                st.image(
                    highlight(raw, v["page"], [v["bounds"], *v["regions"][:2]]), width="stretch"
                )
        if v.get("votes"):
            with st.expander("Compare three OCR readings"):
                st.table(
                    [
                        {"DPI": dpi, periods[0]: values[0], periods[1]: values[1]}
                        for dpi, values in zip([310, 410, 520], v["votes"])
                    ]
                )
                st.caption(
                    "The same OCR engine read all three images. Agreement can still repeat a mistake."
                )
    with st.expander("Processing details"):
        st.table(result["pages"])
        st.caption(
            "Peak model worker memory "
            + str(result["peak_worker_mib"])
            + " MiB. The page timings exclude model startup and repeated OCR."
        )
        for n in meta["pages"]:
            link(code, n)
    download(result, code + "-statement")


def notes():
    """Inspect the facility context of a proposed covenant."""
    st.subheader("Check a numbered credit facility")
    st.caption(
        "JARR has two investment loans from the same lender. Compare D06 and D08, then use D09 to omit the loan number."
    )

    def label(i):
        """Label the requested credit disclosure."""
        q = TASKS[i]
        return " · ".join(
            [i, q["doc"], q["entity"], q["bank"], q["metric"]]
            + (["Loan " + q["facility"]] if q["facility"] else [])
        )

    key = st.selectbox(
        "Credit note question", ["D08", *(i for i in TASKS if i != "D08")], format_func=label
    )
    q = TASKS[key]
    code = q["doc"]
    raw = verified(code)
    if st.button("Check loan note with Qwen", type="primary"):
        st.session_state.pop("numbered_result", None)
        with st.spinner("Checking lender, facility and metric…"):
            start = perf_counter()
            result = note(key, lambda opts, q: worker().choose(opts, q))
            st.session_state.numbered_result = (key, result, round((perf_counter() - start) * 1000))
    state = st.session_state.get("numbered_result")
    if not state or state[0] != key:
        return
    _, r, ms = state
    term = r["proposal"]
    if not term:
        st.warning(
            "Review held · " + r["status"] + ". Confirm the facility number and source clause."
        )
        st.caption("Qwen skipped" if not r["ms"] else "Metric selection failed validation")
        return
    op = {">=": "≥", "<=": "≤"}.get(term["op"], term["op"])
    st.subheader(f"{q['metric']} {op} {term['value']}× · disclosed limit")
    st.caption(
        "Disclosure only. Verify the scope, effective year, testing dates and amendments. A future test is not a current requirement."
    )
    intro = term.get("facility", {}).get("intro")
    if intro:
        st.markdown("**Agreement reference**  " + intro["reference"])
    else:
        st.caption("Agreement number unresolved.")
    for col, (title, e) in zip(
        st.columns(2),
        [
            ("Facility introduction" if intro else "Lender", intro or term["bank"]),
            ("Covenant", term),
        ],
    ):
        with col:
            st.markdown("**" + title + "**")
            st.image(highlight(raw, e["page"], [e["bounds"]]), width="stretch")
            link(code, e["page"])
    with st.expander("Borrower and heading evidence"):
        for e in (term["subject"], term["bank"], term.get("facility", {}).get("heading")):
            if e:
                st.text(e["text"])
                st.image(highlight(raw, e["page"], [e["bounds"]]), width="stretch")
    st.caption(f"Local Qwen {r['ms']} ms · {ms} ms total including parsing")
    download(
        dict(
            question=q,
            source=SOURCES[code],
            result=r,
            use="Verify dates and scope manually. No credit decision.",
        ),
        code + "-" + key,
    )


def render():
    """Display the selected document intelligence task."""
    st.caption(
        "Choose a statement, loan note or scan to verify against its original page. Check uncertain readings manually."
    )
    mode = st.radio(
        "Evidence type",
        ["Statement verification", "Loan notes", "Scan lab", "Full report"],
        horizontal=True,
        label_visibility="collapsed",
    )
    try:
        if mode == "Full report":
            automatic_view.render()
        elif mode == "Scan lab":
            scan_view.render()
        elif mode == "Loan notes":
            notes()
        else:
            statements()
    except (ImportError, FileNotFoundError):
        st.info(
            "Restore the selected public filings and install the local model assets from the README."
        )
        st.code(
            "python scripts/fetch_filings.py "
            + (
                "--auto"
                if mode == "Full report"
                else "--scan"
                if mode == "Scan lab"
                else "--advanced"
            ),
            language="bash",
        )
    except (OSError, ValueError, RuntimeError, TimeoutError, subprocess.SubprocessError):
        st.warning(
            "Review paused. Check the source revision, local model environment and OCR assets."
        )

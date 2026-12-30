"""Full-document search, both periods and source highlights."""

import atexit
import json
import streamlit as st
from credit_review.service import ROOT
from credit_review.auto.review import SOURCES, StatementWorker, analyze, content, proof
from credit_review.auto.decode import FIELDS


@st.cache_resource
def worker():
    """Reuse the statement classifier for subsequent page searches."""
    model = StatementWorker()
    atexit.register(model.close)
    return model


def benchmark():
    """Show the retrieval and extraction results by experiment."""
    st.subheader("Can the reader find the statement on its own?")
    stats = []
    for name, file in [
        ("First blind run", "scorecard"),
        ("New reports after revision", "fresh_scorecard"),
    ]:
        rows = [
            r
            for r in json.loads((ROOT / f"reports/auto/{file}.json").read_text())["summary"]
            if r["mode"] == "result"
        ]

        def total(k):
            """Sum the selected benchmark count across the study rows."""
            return sum(r[k] for r in rows)

        stats.append(
            dict(
                Study=name,
                Pages=f"{total('hybrid_tp')} / {total('pages')}",
                Pairs=f"{total('correct')} / {len(rows) * 5}",
                Wrong=total("wrong"),
                Held=total("held"),
                Ratios=f"{total('ratio_returned')} / {len(rows)}",
            )
        )
    st.table(stats)
    st.caption(
        "Each pair requires two correct amounts, source page, dates, currency and scale. On replay the revised reader transcribed 30/30 first-test pairs but held two ratios. Grouped page search matched MiniLM on these documents."
    )


def render():
    """Walk through statement discovery without supplying a page number."""
    st.subheader("Find the balance sheet")
    st.caption(
        "Select a complete public filing. The reader locates statement pages, reporting dates and two columns of amounts. No page or row hints are supplied."
    )
    code = st.selectbox(
        "Full report",
        list(SOURCES),
        format_func=lambda k: f"{k} · {SOURCES[k]['sector']} · {SOURCES[k]['pages']} pages",
    )
    source = SOURCES[code]
    st.markdown(f"[Open original PDF]({source['url']}) · {source['split']} sample")
    semantic = st.toggle(
        "Use multilingual MiniLM",
        value=True,
        help="Compare semantic ranking with the same layout and grouping logic alone.",
    )
    identity = (code, semantic)
    if st.session_state.get("full_identity") != identity:
        st.session_state.pop("full_result", None)
        st.session_state.full_identity = identity
    if st.button("Analyze full report", type="primary"):
        st.session_state.pop("full_result", None)
        with st.spinner("Searching the filing and checking both periods…"):
            st.session_state.full_result = analyze(
                code, content(code), worker() if semantic else None
            )
    audit = st.session_state.get("full_result")
    if not audit:
        return
    r = audit["result"]
    pages = ", ".join(str(n) for n in audit["selected"]) or "None"
    st.caption(
        f"{audit['pages']} pages searched · Selected pages {pages} · {audit['method']} · {audit['elapsed_ms'] / 1000:.2f} s"
    )
    if r["reasons"]:
        st.warning("Current ratio held for review. " + " · ".join(r["reasons"]))
    if r["fields"]:
        dates = r["dates"]
        scale = {1: "units", 1000: "thousands", 1000000: "millions", 1000000000: "billions"}[
            r["scale"]
        ]
        scope = next(iter(r["headers"].values()))["scope"]
        st.markdown(f"**{r['currency']} · {scale}**  /  {scope} scope  /  Amounts as printed")
        if r["ratios"]:
            for c, d, v in zip(st.columns(2), dates, r["ratios"]):
                c.metric("Indicative current ratio · " + d, v + "×")
        fields = dict(r["fields"])
        labels = dict(FIELDS)
        if r.get("bridge"):
            fields["bridge"] = r["bridge"]
            labels["bridge"] = "Temporary syirkah funds"
        options = [k for k in labels if k in fields]
        st.dataframe(
            [
                {
                    "Statement row": labels[k],
                    **{d: f"{int(v):,}" for d, v in zip(dates, fields[k]["values"])},
                    "PDF page": str(fields[k]["page"]),
                }
                for k in options
            ],
            hide_index=True,
            width="stretch",
        )
        key = st.selectbox(
            "Inspect source row", options, format_func=labels.get, key="inspect_auto_" + code
        )
        item = fields[key]
        n = item["page"]
        st.markdown(
            f"[PDF page {n}]({source['url']}#page={n}) · {item['method'].capitalize()} · Check both highlighted columns"
        )
        for image in proof(content(code), audit, key):
            st.image(image, width="stretch")
    with st.expander("Page ranking and timing"):
        st.caption(
            f"Inventory {audit['inventory_ms']} ms · Model inference {audit['semantic_ms']} ms · Model load included in overall time. Scores are ranking signals, not probabilities."
        )
        st.dataframe(audit["ranking"], hide_index=True, width="stretch")
    st.caption("For analyst verification only. No figures are sent to the credit decision engine.")
    st.download_button(
        "Download statement audit",
        json.dumps(audit, indent=2),
        file_name=code + "-statement.json",
        mime="application/json",
        on_click="ignore",
    )

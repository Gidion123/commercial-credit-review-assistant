"""Public financial analysis, with distinct historical and hypothetical outputs."""

import atexit
from decimal import Decimal
import json
import streamlit as st
from review_controls import rate_control
from credit_review.service import ROOT
from credit_review.credit_analysis.reader import NAMES
from credit_review.credit_analysis.review import SOURCES, MemoWorker, review, preview, memo
from credit_review.credit_analysis.metrics import scenario


@st.cache_resource
def worker():
    """Reuse the optional financial memo worker across requests."""
    w = MemoWorker()
    atexit.register(w.close)
    return w


def benchmark():
    """Display the study results for financial extraction and checks."""
    st.subheader("Can the reader connect earnings and cash?")
    metrics = json.loads((ROOT / "reports/finance/scorecard.json").read_text())
    names = {
        ("blind", "extraction"): "First blind run",
        ("blind", "repair"): "Repair replay",
        ("transfer", "extraction"): "New issuer test",
    }
    st.table(
        [
            {
                "Test": names[(r["split"], r["run"])],
                "Exact pairs": f"{r['exact']} / {r['total']}",
                "Incorrect": r["wrong"],
                "Held": r["held"],
            }
            for r in metrics
            if r["block"] == "core" and r["split"] != "dev"
        ]
    )
    st.caption(
        "Five rows per issuer. Correct means both amounts, signs, years, scale, currency and page match. The last repairs reached 40/40 on replay of the eight evaluation reports. Memo priority and ratio inputs are assessed separately."
    )


def value(x):
    """Format a financial value in the printed unit."""
    return "Held" if x is None else f"{int(x):,}"


def history(data):
    """Compare the current and prior reporting periods."""
    r = data["result"]
    cols = st.columns(3)
    for c, k in zip(cols, ["sales", "profit", "cfo"]):
        row = r["fields"].get(k)
        if row:
            a, b = map(int, row["values"])
            delta = f"{(a - b) / b:+.1%} vs prior year" if b > 0 else None
            c.metric(NAMES[k], value(a), delta)
        else:
            c.metric(NAMES[k], "Held")
    if "profit" in r["fields"] and "cfo" in r["fields"]:
        a, b = map(int, r["fields"]["profit"]["values"])
        c, d = map(int, r["fields"]["cfo"]["values"])
        if a > b and c < d:
            st.info(
                "Profit rose while operating cash fell. Inspect collections, inventory and payment timing."
            )
        if a < b and c > d:
            st.info("Profit fell while operating cash rose. Check whether cash releases can recur.")
    periods = data["checks"]["periods"]
    years = [str(x) for x in r["basis"]["years"]]
    table = []
    for k, label in [
        ("margin", "Net margin"),
        ("conversion", "Operating cash / profit"),
        ("leverage", "Liabilities / equity"),
        ("finance_cover", "Finance cost coverage · proxy"),
    ]:
        vals = [p[k] for p in periods]
        table.append(
            {
                "Historical indicator": label,
                **{
                    year: (
                        "Held"
                        if x is None
                        else f"{Decimal(x) * 100:.1f}%"
                        if k == "margin"
                        else x + "×"
                    )
                    for x, year in zip(vals, years)
                },
            }
        )
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption(
        "Finance cost coverage uses pretax profit plus the absolute finance cost, divided by that cost. Finance costs can include fees. The leverage measure includes all liabilities."
    )
    checks = [
        dict(Check=k, **{year: p["checks"].get(k, "—") for year, p in zip(years, periods)})
        for k in periods[0]["checks"]
    ]
    with st.expander("Reconciliation details", expanded=data["checks"]["state"] == "manual review"):
        st.table(checks)
        st.caption(
            "A match only confirms the displayed arithmetic. Missing or conflicting evidence requires review."
        )


def evidence(data):
    """Show the original row for a selected financial claim."""
    r = data["result"]
    years = [str(x) for x in r["basis"]["years"]]
    st.dataframe(
        [
            {
                "Statement item": NAMES[k],
                **{year: value(x) for year, x in zip(years, v["values"])},
                "Page": v["page"],
            }
            for k, v in r["fields"].items()
        ],
        hide_index=True,
        width="stretch",
    )
    key = st.selectbox(
        "Trace a figure", list(r["fields"]), format_func=NAMES.get, key="trace_fin_" + data["code"]
    )
    item = r["fields"][key]
    n = item["page"]
    st.markdown(f"[PDF page {n}]({data['source']['url']}#page={n}) · {item['label'].capitalize()}")
    for im in preview(data, key):
        st.image(im, width="stretch")


def sensitivity(data):
    """Collect hypothetical inputs separately from reported figures."""
    r = data["result"]
    st.markdown("**Hypothetical annual inputs**")
    st.caption(
        "Use the printed units above. Enter plain numbers without thousands separators. Blank means unavailable. These assumptions are separate from reported amounts and contractual tests."
    )
    labels = {
        "debt": "Interest-bearing debt",
        "floating": "Unhedged floating debt",
        "interest": "Annual interest",
        "da": "Depreciation and amortization",
        "principal": "Scheduled principal",
        "cfads": "Cash available for debt service",
    }
    saved = st.session_state.get("scenario_inputs", {})
    cols = st.columns(3)
    inputs = {
        k: cols[i % 3]
        .text_input(
            label,
            value=saved.get(k, ""),
            key="sim_" + data["code"] + "_" + k,
            placeholder="Unknown",
        )
        .strip()
        for i, (k, label) in enumerate(labels.items())
    }
    inputs["bps"] = rate_control("bps_" + data["code"], saved.get("bps", 100))
    st.session_state.scenario_inputs = inputs.copy()
    try:
        v = scenario(r, inputs)
    except ValueError as e:
        st.warning(str(e))
        return None

    def fmt(k, ratio=True):
        """Format a scenario result while preserving missing values."""
        return "Held" if v[k] is None else v[k] + ("×" if ratio else "")

    st.table(
        [
            {"Scenario": label, "Base": fmt(k), "After rate increase": fmt("stressed_" + k)}
            for k, label in [("dscr", "DSCR"), ("icr", "Interest coverage")]
        ]
    )
    st.caption(
        "Debt / equity · "
        + fmt("der")
        + "   |   EBITDA estimate · "
        + fmt("ebitda", False)
        + "   |   Additional annual interest · "
        + fmt("extra", False)
    )
    with st.expander("Assumptions and formulas"):
        st.write(
            "Annual interest is assumed to equal both interest expense and scheduled cash interest. EBIT estimate = pretax profit + annual interest. EBITDA estimate adds depreciation and amortization. Interest coverage = EBIT estimate / interest. Debt / equity uses entered debt and the latest reported equity."
        )
        st.write(
            "DSCR = cash available for debt service / (scheduled principal + interest). Additional annual interest = floating debt × basis points / 10,000. EBIT, cash available and principal stay constant for one year. No hedge changes, tax effects or refinancing."
        )
    return dict(inputs=inputs, estimates=v, hypothetical=True)


def render():
    """Display the statement review and analyst follow-up."""
    st.subheader("Earnings and cash flow")
    st.caption(
        "Compare two years of earnings and cash flow, then trace unusual movements to the filing."
    )
    a, b = st.columns([3, 1], vertical_alignment="bottom")
    code = a.selectbox(
        "Annual filing",
        sorted(SOURCES, key=lambda k: (k != "CTRA", k)),
        format_func=lambda k: f"{k} · {SOURCES[k]['sector']} · {SOURCES[k]['pages']} pages",
    )
    if code != st.session_state.get("credit_code"):
        st.session_state.credit_code = code
        st.session_state.pop("credit_scenario", None)
        st.session_state.pop("scenario_inputs", None)
        st.session_state.pop("financial_review", None)
        st.session_state.pop("credit_memo", None)
    if b.button("Read statements", type="primary", width="stretch"):
        st.session_state.pop("financial_review", None)
        st.session_state.pop("credit_memo", None)
        try:
            with st.spinner("Checking signs, periods and balances…"):
                st.session_state.financial_review = review(code)
        except (ValueError, OSError, RuntimeError):
            st.warning(
                "Report unavailable or revision changed. Restore the registered PDF before review."
            )
            st.code("python scripts/fetch_filings.py --finance " + code)
            return
    data = st.session_state.get("financial_review")
    if not data:
        st.markdown(f"[Open source filing]({SOURCES[code]['url']})")
        st.caption(
            "Read the statements to compare earnings with cash, inspect source rows, model a rate increase or draft a cited review memo."
        )
        return
    r = data["result"]
    if not r["basis"] or not r["fields"]:
        st.warning("Review held. Confirm the reporting dates, units and original statements.")
        return
    unit = {1: "units", 1000: "thousands", 1000000: "millions", 1000000000: "billions"}[
        r["basis"]["scale"]
    ]
    st.markdown(
        f"**{code} · {r['basis']['currency']} {unit}** · [Original PDF]({data['source']['url']}) · {data['ms']} ms"
    )
    if data["checks"]["state"] == "manual review":
        st.warning(
            "Manual review required. Check missing inputs and reconciliation differences before relying on these figures."
        )
    else:
        st.caption("Selected checks matched · Confirm the figures against the original statements.")
    if any(h["marked"] for h in r["headers"].values()):
        st.caption("Footnote marker detected. Check the comparative figures for restatements.")
    mode = st.radio(
        "Analysis view",
        ["Overview", "Source rows", "Rate scenario", "Credit memo"],
        horizontal=True,
        label_visibility="collapsed",
    )
    what_if = st.session_state.get("credit_scenario")
    if mode == "Overview":
        history(data)
    elif mode == "Source rows":
        try:
            evidence(data)
        except (OSError, ValueError):
            st.warning("Unable to verify the source. Read the filing again.")
    elif mode == "Rate scenario":
        what_if = sensitivity(data)
        st.session_state.credit_scenario = what_if
    else:
        st.caption(
            "Local Qwen ranks the evidence. Code checks the order and inserts the reported figures, page citations and review conditions. Hypothetical inputs are excluded."
        )
        if st.button("Draft memo with Qwen"):
            st.session_state.pop("credit_memo", None)
            try:
                with st.spinner("Ranking evidence locally…"):
                    st.session_state.credit_memo = memo(data, worker())
            except (OSError, RuntimeError, TimeoutError, ValueError):
                st.warning("Local model unavailable. Check the optional model setup in the README.")
        note = st.session_state.get("credit_memo")
        if note:
            status = (
                "Model order checked"
                if note["accepted"]
                else "Invalid model order · safe template used"
            )
            if note.get("adjusted"):
                status += " · declining indicator moved first"
            st.caption(f"{status} · {note['elapsed_ms']} ms")
            st.text(note["text"])
            st.download_button(
                "Download memo",
                note["text"],
                file_name=code + "-review.md",
                mime="text/markdown",
                on_click="ignore",
            )
    if what_if and any(str(v) for k, v in what_if["inputs"].items() if k != "bps"):
        st.caption(
            "The evidence file includes your hypothetical rate scenario. The historical memo excludes it."
        )
    payload = dict(data, scenario=what_if, memo=st.session_state.get("credit_memo"))
    st.download_button(
        "Download credit evidence",
        json.dumps(payload, indent=2),
        file_name=code + "-financial.json",
        mime="application/json",
        on_click="ignore",
    )

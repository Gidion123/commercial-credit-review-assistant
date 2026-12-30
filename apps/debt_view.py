"""Evidence-led review of debt, liquidity disclosures and repricing assumptions."""

import atexit
import json
from decimal import Decimal
import streamlit as st
from review_controls import rate_control
from credit_review.service import ROOT
from credit_review.debt.capacity import historical, stress
from credit_review.debt.review import SOURCES, review, comparison, preview, scan_page, DebtWorker

LABELS = {
    "note_short": "Note · short-term bank balance",
    "note_long": "Note · long-term bank balance",
    "note_bonds": "Note · bonds",
    "note_leases": "Note · leases",
    "short": "Short-term bank loans",
    "current": "Current portion of long-term bank loans",
    "long": "Non-current bank loans",
    "lease_cur": "Current leases",
    "lease_long": "Non-current leases",
    "due_short": "Short-term bank payments",
    "due_long": "Long-term bank payments",
    "due_bank": "Bank payments",
    "due_lease": "Lease payments",
    "pbt": "Profit before tax",
    "cost": "Finance or interest expense",
    "paid": "Interest paid",
    "paid_mixed": "Interest and other charges paid",
    "fixed": "Fixed-rate borrowing",
    "floating": "Floating-rate borrowing",
    "loan_interest": "Interest on loans",
    "lease_interest": "Lease interest",
    "bond_interest": "Bond interest",
    "operating": "Operating profit",
    "depreciation": "Depreciation and amortization",
}


@st.cache_resource
def model():
    """Keep the optional debt ranking worker available between requests."""
    obj = DebtWorker()
    atexit.register(obj.close)
    return obj


def fmt(x):
    """Format a reported amount without turning missing evidence into zero."""
    return "Held" if x is None else f"{Decimal(x):,f}"


def benchmark():
    """Show the recorded debt review comparisons."""
    st.subheader("Can the reader distinguish debt from payments?")
    items = json.loads((ROOT / "reports/debt/scorecard.json").read_text())
    rows = []
    for item in items:
        if item["split"] == "dev":
            continue

        def score(key):
            """Display the recorded result for one comparison."""
            z = item[key]
            return f"{z.get('exact', 0)} / {sum(z.values())}"

        rows.append(
            {
                "Group": item["split"].title(),
                "Run": item["stage"],
                "Statements": score("statement"),
                "First year": score("maturity"),
                "Held": sum(item[k].get("hold", 0) for k in ("statement", "maturity")),
            }
        )
    st.table(rows)
    st.caption(
        "Each first run used a different frozen reader. Replays include repairs informed by those documents. Unverified OCR is excluded. One label review pass."
    )


def summary(data, allrows):
    """Separate book balances from scheduled payments in the overview."""
    s = data["summary"]
    left, middle, right = st.columns(3)
    left.metric("Bank balances found", fmt(s["bank"]))
    middle.metric("Bank payments within a year", fmt(s["due"]))
    right.metric("Lease balances found", fmt(s["leases"]))
    st.caption(
        "Only recognized rows are added. First-year payments can include interest. Bank balances may omit other borrowing, bonds and mixed lender lines. Held means unavailable."
    )
    if data["bridge"]:
        b = data["bridge"]
        st.markdown(
            f"**Reconciled carrying values** · Banks {fmt(b['bank'])} + bonds {fmt(allrows['note_bonds']['value'])} + leases {fmt(allrows['note_leases']['value'])} = {fmt(b['total'])}. This matches the rate split."
        )
        st.caption(
            "The bank subtotal comes from the maturity note. The statement and the note overlap. Review the comparative restatement footnotes before comparing years."
        )
    if "fixed" in allrows and "floating" in allrows:
        f = allrows["floating"]["value"]
        total = f + allrows["fixed"]["value"]
        if total:
            st.info(
                f"Floating loans represent {f / total:.1%} of the disclosed rate split. Check the hedge position and reset dates before using a shock."
            )
    elif s["bank"] is None:
        st.warning(
            "No separate bank balances verified. Inspect mixed lender lines and the debt notes before drawing conclusions."
        )
    if data["report"].get("ambiguous"):
        st.warning(
            "Competing rows held. Confirm the affected line items in the original statements."
        )
    st.markdown("#### Statement and note evidence")
    records = []
    for key, r in allrows.items():
        usage = (
            "First year"
            if key.startswith("due_")
            else "Cash paid"
            if key.startswith("paid")
            else "Rate split"
            if key in ("fixed", "floating")
            else "Earnings"
            if key in ("pbt", "cost", "operating", "depreciation") or key.endswith("_interest")
            else "Carrying value"
        )
        if key.startswith("note_"):
            usage = "Note balance"
        records.append(
            {
                "Basis": usage,
                "Item": LABELS[key],
                "Signed amount": fmt(r["value"]),
                "PDF page": r["page"],
            }
        )
    st.dataframe(records, hide_index=True, width="stretch", height=min(450, 42 + len(records) * 35))
    v = historical(data["report"], data["details"], 0)
    st.caption(
        "Finance cost coverage · "
        + (s["finance_proxy"] + "×" if s["finance_proxy"] else "Held")
        + "    |    Operating profit plus D&A · "
        + fmt(v["ebitda_proxy"])
    )
    with st.expander("How to interpret these figures"):
        st.write(
            "Finance cost coverage = (pretax profit + absolute finance costs) / absolute finance costs. Charges may include fees. Operating profit plus depreciation and amortization is an EBITDA proxy. Neither is a facility test."
        )
        st.write(
            "First-year amounts preserve printed signs in the table. The headline shows payment magnitudes. Check whether disclosures use opening balances, cash flows or undiscounted payments. Never add the rate split to the debt ledger."
        )
        st.write(
            "For missing inputs, obtain the facility schedule, borrower-only statements, rate reset dates and agreement definition of cash available for debt service."
        )


def inspect(data, rows):
    """Display the original page supporting a selected figure."""
    code = data["code"]
    key = st.selectbox("Evidence row", list(rows), format_func=LABELS.get, key="debt_row_" + code)
    row = rows[key]
    st.markdown(
        f"**{fmt(row['value'])}** · [PDF page {row['page']}]({data['source']['url']}#page={row['page']}) · {row['label']}"
    )
    st.caption("Printed values · " + row["printed"])
    if "total" in row:
        st.caption(
            "No printed row total verified."
            if row["total"] is None
            else "All maturity buckets combined · "
            + " + ".join(fmt(x) for x in row["components"])
            + " = "
            + fmt(row["total"])
        )
    for img in preview(data, key):
        st.image(img, width="stretch")


def sensitivity(data):
    """Collect explicit loan and cash inputs for a hypothetical rate change."""
    code = data["code"]
    saved = st.session_state.get("debt_inputs", {})
    st.markdown("#### Annual repricing")
    shock = rate_control("debt_bp_" + code, saved.get("bps", 100))
    calc = historical(data["report"], data["details"], shock)
    if calc["full_repricing"] is not None:
        left, right = st.columns(2)
        left.metric("Reported floating loans", fmt(data["details"]["floating"]["value"]))
        right.metric("Additional annual interest", fmt(calc["full_repricing"]))
        st.caption(
            calc["assumption"]
            + " This separate illustration does not populate the contract inputs."
        )
    else:
        st.caption(
            "An explicit floating balance was unavailable. Rate language alone cannot establish an amount."
        )
    st.markdown("#### Repayment assumptions")
    st.caption(
        "Enter plain numbers in the printed units. Keep borrower, period and debt scope consistent. Empty fields remain unknown. All entries are hypothetical."
    )
    labels = {
        "debt": "Interest-bearing debt",
        "floating": "Unhedged floating debt",
        "principal": "Scheduled principal",
        "cash_interest": "Cash interest due",
        "cfads": "Cash available for debt service",
        "expense": "Interest expense",
        "da": "Depreciation and amortization",
    }
    cols = st.columns(3)
    inputs = {
        k: cols[i % 3]
        .text_input(v, value=saved.get(k, ""), placeholder="Unknown", key="debt_" + code + k)
        .strip()
        for i, (k, v) in enumerate(labels.items())
    }
    inputs["bps"] = shock
    st.session_state.debt_inputs = inputs.copy()
    try:
        result = stress(data["report"], inputs)
    except ValueError as e:
        st.warning(str(e))
        return None

    def ratio(k):
        """Format a supported coverage ratio for display."""
        return result[k] + "×" if result[k] is not None else "Held"

    st.table(
        [
            {"Metric": label, "Base": ratio(k), "After shock": ratio("stressed_" + k)}
            for k, label in [("dscr", "DSCR"), ("icr", "Interest coverage")]
        ]
    )
    st.caption(
        "Debt service · "
        + fmt(result["service"])
        + "    |    Incremental interest · "
        + fmt(result["increment"])
        + "    |    EBITDA estimate · "
        + fmt(result["ebitda"])
    )
    with st.expander("Calculation assumptions"):
        st.write(
            "DSCR = CFADS / (principal + cash interest due). EBIT estimate = pretax profit + entered interest expense. Interest coverage = EBIT estimate / interest expense. EBITDA adds entered D&A. The shock adds unhedged floating debt × bp / 10,000 to both interest denominators. CFADS, EBIT and principal stay fixed. No changes to hedging, taxes or refinancing."
        )
    return dict(inputs=inputs, estimates=result, disclosed_rate_scenario=calc, hypothetical=True)


def notes(data):
    """Inspect the maturity and pricing disclosures for this issuer."""
    code = data["code"]
    z = data["notes"]
    st.markdown("#### Maturity note search")
    st.caption(
        "Candidates only. The first five lexical pages feed the table reader. MiniLM provides a second ranking for review."
    )
    if z["notes"]:
        if st.button("Compare with MiniLM"):
            with st.spinner("Scoring candidate notes locally…"):
                st.session_state.debt_ranking = comparison(data, model())
        rank = st.session_state.get("debt_ranking")
        if rank:
            st.caption(f"Local MiniLM · {rank['model_ms']} ms inference")
        st.table(
            [
                {
                    "Rank": i + 1,
                    "Lexical page": v["page"],
                    "Hybrid page": rank["pages"][i]["page"] if rank else "—",
                }
                for i, v in enumerate(z["notes"][:5])
            ]
        )
    st.markdown("#### Rate disclosures")
    st.caption(
        "Review these references for the relevant borrower, period and instrument. A mention may concern another facility."
    )
    for row in z["rates"][:8]:
        st.markdown(
            f"[{row['signal']} · PDF page {row['page']}]({data['source']['url']}#page={row['page']})"
        )
        st.text(row["excerpt"])
    if not z["rates"]:
        st.caption("No explicit rate-language match in the text layer.")
    if not data["report"]["fields"]:
        st.markdown("#### Inspect a scanned page")
        n = st.number_input("PDF page", 1, data["source"]["pages"], 1, key="manual_page_" + code)
        if st.button("Read with Tesseract"):
            with st.spinner("Reading the page locally…"):
                st.session_state.scan_candidate = scan_page(code, n)
        o = st.session_state.get("scan_candidate")
        if o and o["page"] == n:
            st.warning("OCR candidates for manual review only. Excluded from calculations.")
            st.markdown(f"[Original page {n}]({data['source']['url']}#page={n}) · {o['ms']} ms")
            st.text("\n".join(o["rows"]) or "No matching OCR rows.")


def render():
    """Guide the analyst through the selected debt review."""
    st.subheader("Debt and repayment capacity")
    st.caption(
        "Compare reported balances with payments due. Check the maturity schedule before estimating repayment capacity."
    )
    a, b = st.columns([3, 1], vertical_alignment="bottom")
    code = a.selectbox(
        "Debt filing",
        sorted(SOURCES, key=lambda c: (c != "TLKM", c)),
        format_func=lambda c: f"{c} · {SOURCES[c]['pages']} pages",
    )
    if st.session_state.get("active_debt") != code:
        for k in ["debt_inputs", "debt_result", "debt_case", "debt_ranking", "scan_candidate"]:
            st.session_state.pop(k, None)
        st.session_state.active_debt = code
    if b.button("Analyze debt", type="primary", width="stretch"):
        st.session_state.pop("debt_result", None)
        try:
            with st.spinner("Checking loan balances and maturity columns…"):
                st.session_state.debt_result = review(code)
        except (OSError, RuntimeError, ValueError):
            st.warning(
                "Unable to verify the registered PDF. Check its revision and local availability."
            )
            st.code("python scripts/fetch_filings.py --debt " + code)
    data = st.session_state.get("debt_result")
    if not data:
        st.markdown(f"[Open filing]({SOURCES[code]['url']})")
        st.write(
            "Start with TLKM to compare fixed and floating loans. Try MAPA to trace three payment buckets or ULTJ to inspect scanned statements."
        )
        return
    report = data["report"]
    rows = {**report["fields"], **data["details"], **(data["bridge"] or {}).get("evidence", {})}
    unit = {1: "units", 1000: "thousands", 1000000: "millions", 1000000000: "billions"}.get(
        report.get("scale")
    )
    st.markdown(
        f"**{code} · {('IDR ' + unit) if unit else 'Unverified units'}** · [Original PDF]({data['source']['url']}) · {data['ms']} ms"
    )
    if not rows:
        st.warning(
            "Manual review required. No verified statement basis. Inspect the original filing or run OCR on a selected page."
        )
    try:
        if rows:
            mode = st.radio(
                "Debt view",
                ["Debt overview", "Trace amounts", "Rate stress", "Disclosure search"],
                horizontal=True,
                key="debt_mode_" + code,
                label_visibility="collapsed",
            )
            if mode == "Debt overview":
                summary(data, rows)
            elif mode == "Trace amounts":
                inspect(data, rows)
            elif mode == "Rate stress":
                st.session_state.debt_case = sensitivity(data)
            else:
                notes(data)
        else:
            notes(data)
    except (OSError, RuntimeError, ValueError, TimeoutError, ImportError):
        st.warning(
            "Source or optional model unavailable. Check the registered PDF and local model setup."
        )
    payload = dict(
        data,
        scenario=st.session_state.get("debt_case"),
        comparison=st.session_state.get("debt_ranking"),
    )
    if payload["scenario"]:
        st.caption("Export includes the active hypothetical rate scenario.")
    st.download_button(
        "Download debt evidence",
        json.dumps(payload, indent=2),
        file_name=code + "-debt.json",
        mime="application/json",
        on_click="ignore",
    )

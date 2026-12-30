"""Walk from bank disclosures to a reproducible, fictional review."""

import csv
import json
from decimal import Decimal

import streamlit as st

import demo_view
from credit_review.service import LABELS, ROOT
from credit_review.workflow import case

BANK = "https://cdn1.ocbc.id/asset/media/Feature/AboutOCBC/Hubungan-Investor/"
REPORTS = BANK + "Informasi-Keuangan/Laporan-Keuangan/Laporan-Keuangan-Triwulan/2026/"
ANNUAL = BANK + "Laporan-Tahunan/2025/2025_annual-report-ocbc.pdf#page=9"
ISSUER = (
    "https://iris.co.id/public/file_web_itama/Laporan-Keuangan-PT-IRRA-31-Desember-2025.pdf#page=60"
)
STEPS = ("Bank", "Problem", "Review", "Results")


def quarter(q, page):
    """Link a quarterly statement to a physical PDF page."""
    return f"{REPORTS}laporan-keuangan-triwulan-{q}-2026-tidak-diaudit.pdf#page={page}"


def movements():
    """Calculate trading and total changes from the same six sectors."""
    with (ROOT / "data/research/sectors.csv").open() as f:
        rows = list(csv.DictReader(f))
    changes = {r["sector"]: int(r["sep_impaired"]) - int(r["jun_impaired"]) for r in rows}
    return changes["Trading"], sum(changes.values())


def bank():
    """Explain why the interim balances warranted a closer look."""
    st.subheader("Why trading facilities?")
    st.write(
        "OCBC Indonesia’s gross non-performing loan ratio fell from 2.42% in 2022 to 1.55% "
        "in 2024, then rose to 1.94% in 2025. Which sectors warranted a closer look in 2026?"
    )
    delta, total = movements()
    st.metric("Trading share of the net change in impaired loan balances", f"{delta / total:.1%}")
    st.write(
        f"From June to September 2026, impaired trading loans increased by IDR {delta:,} million. "
        f"Across all sectors, the net increase was IDR {total:,} million."
    )
    st.caption(
        "The annual NPL ratio and interim impaired balances are different measures. The group’s "
        "reporting scope changed. The balance increase alone cannot establish new defaults."
    )
    st.markdown(
        f"[2025 annual report, p. 9]({ANNUAL}) · [June, p. 114]({quarter('ii', 114)}) · "
        f"[September, p. 136]({quarter('iii', 136)}) · Interim consolidated statements, unaudited"
    )
    with st.expander("Compare six sectors"):
        st.image(str(ROOT / "reports/figures/sector-context.png"), width="stretch")
        st.markdown(
            f"Trading’s impaired share was [4.14% in March]({quarter('i', 114)}), "
            "3.38% in June and 3.91% in September."
        )


def problem():
    """Show how one filing can contain two valid lender thresholds."""
    st.subheader("Which loan agreement sets the minimum?")
    st.write(
        "Consumer Banking saw the larger drop in pretax profit. Commercial lending offered a "
        "question I could test against a public source. Can a reviewer assign the right condition "
        "when a company borrows from two banks?"
    )
    st.markdown(
        f"[Itama Ranoraya, FY2025, Note 9, p. 60]({ISSUER}) lists two minimum debt service "
        "coverage ratios (DSCR) under separate lender headings."
    )
    st.table(
        [
            {"Lender": "PT Bank OCBC NISP Tbk", "Minimum DSCR": "1.25×"},
            {"Lender": "PT Bank CTBC Indonesia", "Minimum DSCR": "1.10×"},
        ]
    )
    st.write(
        "A search for the ratio alone could return either limit. The reviewer needs the lender, "
        "facility and signed agreement before deciding whether to escalate."
    )
    st.caption(
        "The disclosure establishes the two thresholds. It cannot establish a particular "
        "breach or waiver. The next step uses fictional agreements and cash flows."
    )


def review():
    """Change the lender while holding the borrower’s repayment figures fixed."""
    st.subheader("One borrower, two different actions")
    st.write(
        "Meranti Packaging is fictional. It has IDR 1,200 million available for principal of "
        "400 million and interest of 600 million. Change the lender while keeping cash flows fixed."
    )
    code = st.radio(
        "Choose a signed facility",
        ["MP-1", "MP-2"],
        horizontal=True,
        format_func=lambda k: {"MP-1": "Delta Bank · MP-1", "MP-2": "Lake Bank · MP-2"}[k],
    )
    result = case.contract(case.new(code))["result"]
    a, b, c = st.columns(3)
    a.metric("Current DSCR", f"{Decimal(result['actual']):.2f}×")
    b.metric("Minimum", f"{Decimal(result['limit']):.2f}×")
    c.metric("Headroom", f"{Decimal(result['margin']):+.2f}×")
    show = st.warning if result["action"] == "escalate" else st.success
    show(f"**{LABELS[result['action']]}** · {result['follow']}")
    st.caption(
        f"Signed reference {result['ref']} · DSCR = cash ÷ (principal + interest). "
        "The rules engine calculates this comparison. The full review offers an optional local model check on equipped workstations."
    )
    with st.expander("Inspect the agreement and prepare the memo"):
        st.caption("Opening the full review replaces your draft. Download any work you need first.")
        st.button(f"Review {code}", on_click=demo_view.select_case, args=(code,))


def results(open_view):
    """Contrast verified actions with the rules baseline on fresh cases."""
    st.subheader("What did the assistant resolve?")
    st.write(
        "The comparison flags Delta’s shortfall and lets Lake’s review continue. It makes the "
        "source and the reason for each action visible. The analyst still decides what to do."
    )
    counts = json.loads((ROOT / "reports/fresh-Auto-extended.json").read_text())["counts"]
    n = counts["attempts"]
    a, b, c = st.columns(3)
    a.metric("Qwen exact terms", f"{counts['exact']}/{n}")
    b.metric("Verified actions", f"{counts['correct']}/{n}")
    c.metric("Rules correct", f"{counts['rules_correct']}/{n}")
    st.write(
        f"In this separate synthetic test, verification held {counts['rejected']} cases for review. "
        "Rules handled one more action correctly. Qwen remains an optional second reading."
    )
    st.info(
        "Next test with analysts · Compare time to a verified memo and count missed escalations "
        "on independently labelled cases. Savings and credit losses have not been measured."
    )
    st.button("Inspect AI evaluation", on_click=open_view, args=("AI evaluation",), type="primary")


def move(step):
    """Switch stages without opening a borrower draft."""
    st.session_state.research_step = step


def render(open_view):
    """Walk from the bank disclosures to a testable analyst decision."""
    st.html(
        '<div class="cover"><small>Independent case study</small><h2>From OCBC’s reports to a credit review</h2><div class="sub">Public evidence and a fictional facility test</div></div>'
    )
    step = st.segmented_control(
        "Case study",
        STEPS,
        default=STEPS[0],
        required=True,
        key="research_step",
        width="stretch",
        label_visibility="collapsed",
    )
    i = STEPS.index(step)
    if step == "Results":
        results(open_view)
    else:
        (bank, problem, review)[i]()
        st.button(
            "Next · " + STEPS[i + 1],
            on_click=move,
            args=(STEPS[i + 1],),
            type="primary",
            width="stretch",
        )

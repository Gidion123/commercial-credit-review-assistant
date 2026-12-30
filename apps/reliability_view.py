"""Evidence review for the active filing and separate offline evaluation results."""

import json
import streamlit as st
from credit_review.service import ROOT
from credit_review.workflow.case import change
from credit_review.workflow.coverage import SLOTS, rerank
import debt_view
import demo_view


def coverage_note(d):
    """Explain how many debt categories have supporting rows."""
    review = d["coverage"]
    found = review["found"]
    added = sum(x["source"] == "section" for x in found.values())
    text = f"{len(found)} of 5 bank and lease categories located"
    if added:
        text += f" · {added} identified from section headings"
    st.write(text)
    if review["unresolved"]:
        st.caption("Verify separately · " + " · ".join(SLOTS[k] for k in review["unresolved"]))


def evidence(s):
    """Show the exact source heading and page for each reported balance."""
    d = s["case"]["debt"]
    review = d["coverage"]
    with st.expander("Check bank and lease balances"):
        st.caption(
            "FY2025 carrying amounts in printed units. A missing line may be combined, absent or unreadable. Do not treat it as zero."
        )
        for key, label in SLOTS.items():
            row = review["found"].get(key)
            value = f"{row['value']:,}" if row else "Held"
            if row:
                method = "Section" if row["source"] == "section" else "Row"
                link = f"[{method} · p. {row['page']}]({d['source']['url']}#page={row['page']})"
            else:
                link = "Manual check"
            st.markdown(f"**{label}** &nbsp; {value} &nbsp; · &nbsp; {link}")
            if row and row["source"] == "section":
                r = d["report"]["fields"][key]
                st.caption("Source context · " + " → ".join([*r["context"], r["label"]]))
        st.info(
            "For payment capacity, obtain the signed schedule and the borrower’s cash flow definition."
        )
    with st.expander("Inspect maturity pages"):
        st.caption(
            "Search leads only. Confirm the table covers FY2025 liabilities and check each maturity bucket and whether interest is included."
        )
        if not review["lexical_pages"]:
            st.warning("No maturity leads in the text layer. Check the original notes.")
            return
        if not demo_view.PREVIEW and st.button("Compare maturity pages with MiniLM"):
            try:
                with st.spinner("Ranking candidate pages locally…"):
                    change(s, ranking=rerank(d, debt_view.model()))
            except (OSError, RuntimeError, TimeoutError, ValueError, ImportError):
                st.warning("MiniLM unavailable. Original page leads remain available.")
        rank = s.get("ranking")
        if rank:
            st.caption(
                f"MiniLM blend · {rank['model_ms']} ms model time · No change to extracted values"
            )
        for i, p in enumerate(review["lexical_pages"]):
            url = d["source"]["url"]
            text = f"**{i + 1}** &nbsp; [Lexical · p. {p}]({url}#page={p})"
            if rank:
                n = rank["pages"][i]
                text += f" &nbsp; · &nbsp; [MiniLM blend · p. {n}]({url}#page={n})"
            st.markdown(text)
        st.caption(
            "Only the page order is compared. A high rank does not validate a payment amount."
        )


def benchmark():
    """Distinguish first-view issuer tests from replays after repairs."""
    st.subheader("Can the reader handle new issuers?")
    st.caption(
        "FY2025 · Consolidated IDR reports · Five bank and lease categories · Single-author labels"
    )

    def metrics(name):
        """Read saved counts for one issuer cohort."""
        return json.loads((ROOT / "reports/reliability" / (name + "_metrics.json")).read_text())

    for col, (tag, name) in zip(
        st.columns(3),
        [
            ("blind", "First blind · 4 issuers"),
            ("transfer", "Transfer · 5 issuers"),
            ("safety", "Safety · 5 issuers"),
        ],
    ):
        data = metrics(tag)
        a, b = data["baseline"], data["candidate"]
        col.metric(name, f"{b['hit']} / {b['positive']}")
        col.caption(f"v2.2 found {a['hit']} · {b['miss']} withheld · {b['wrong']} incorrect")
    st.write(
        "Only SRAJ contributed to the transfer gain. Each stage used its own frozen parser. Exact recovery requires the right category, signed value, page, year, currency and scale."
    )
    d = metrics("release")
    a, b = d["baseline"], d["candidate"]
    st.info(
        f"Regression after repairs · {a['hit']} → {b['hit']} of {b['positive']} amounts on 19 known filings. This includes development cases and inspected failures."
    )
    st.markdown("#### Finding the FY2025 maturity table")
    z = metrics("retrieval")
    st.table(
        [
            {
                "Ranker": name,
                "First result": f"{z[k]['hits1']} / {z[k]['queries']}",
                "Top three": f"{z[k]['hits3']} / {z[k]['queries']}",
                "MRR": round(z[k]["mrr"], 3),
            }
            for name, k in [("Lexical", "lexical"), ("Lexical + MiniLM", "hybrid")]
        ]
    )
    st.caption(
        "Mean reciprocal rank rewards earlier hits. One ambiguous schedule was excluded. The lexical ranking remains the default. Results apply to finding pages only."
    )
    st.divider()

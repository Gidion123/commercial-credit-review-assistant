"""Trace covenant evidence without changing the signed-terms workflow."""

import json
from time import perf_counter
import streamlit as st
from credit_review.layout.catalog import (
    SOURCES,
    TABLES,
    TASKS,
    candidates,
    highlight,
    inspect_table,
    verified,
)
from credit_review.layout.reader import evaluate
from credit_review.service import ROOT
from scope_view import worker


@st.cache_data(max_entries=6, show_spinner=False)
def lookup(code, digest):
    """Find the candidate evidence for the active request."""
    return candidates(code)


def benchmark():
    """Show recorded layout and boundary failures."""

    def stats(name):
        """Summarize the recorded matches for one experiment."""
        return json.loads((ROOT / "reports/layout" / (name + ".json")).read_text())

    initial = stats("held_metrics")
    replay = stats("revised_held")
    st.subheader("Can the reader follow a lender across a page break?")
    st.caption(
        "Seven issuers · 26 numeric questions · 7 controls. Exact requires both PDF pages, operator and normalized limit. The three cross-page targets share one issuer."
    )
    st.table(
        [
            {
                "Reader": title,
                "Exact / 26": r["exact"],
                "Cross-page / 3": r["cross_exact"],
                "Wrong": r["wrong"],
                "Held": r["miss"],
                "Unsupported / 7": r["unsupported"],
            }
            for title, r in [
                ("v1.5 + Qwen", initial["old"]),
                ("First layout + Qwen", initial["layout"]),
                ("Repaired layout alone · replay", replay["rules"]),
                ("Repaired layout + Qwen · replay", replay["layout"]),
            ]
        ]
    )
    st.caption(
        "The first layout reader lost coverage. After inspecting errors we revised table and heading logic. Qwen withheld one correct rule candidate on replay. A separate ADHI table required another repair, from 0/8 to 8/8 on corrected references. Both repairs need fresh evaluation."
    )


def source(code, n):
    """Link the proposed term to its disclosure."""
    st.markdown(f"[Open {code} · PDF page {n}]({SOURCES[code]['url']}#page={n})")


def show_box(content, code, title, r):
    """Highlight the source coordinates for a candidate."""
    st.markdown(f"**{title}** · p. {r['page']}")
    st.image(highlight(content, r["page"], [r["bounds"]]), width="stretch")
    st.text(r["text"])


def tables():
    """Inspect the relationship between table cells and headings."""
    choices = [(k, n) for k, ns in TABLES.items() for n in ns]
    code, n = st.selectbox("Source table", choices, format_func=lambda x: f"{x[0]} · page {x[1]}")
    content = verified(code)
    rows, sections = inspect_table(content, n)
    if rows:
        names = {v["name"]: v for v in rows}
        selected = st.selectbox(
            "Subsidiary group", names, index=next((j for j, r in enumerate(rows) if r["terms"]), 0)
        )
        row = names[selected]
        st.caption(
            f"{len(rows)} groups · {sum(r['status'] == 'manual split' for r in rows)} need manual separation. Source wording and units are preserved."
        )
        if not row["terms"]:
            st.warning(
                "Separate facilities manually. A unique maturity could not be assigned to this group. Ratio fields withheld."
            )
            boxes = [row["bounds"]]
        else:
            st.markdown("**Maturity**  " + row["maturity"])
            boxes = [row["heading"], row["date_box"]]
            for col, (metric, term) in zip(st.columns(2), row["terms"].items()):
                col.markdown("**" + metric + "**")
                col.text(term["text"])
                boxes.append(term["bounds"])
            st.caption("A capital structure such as 70:30 must retain its original definition.")
        st.image(highlight(content, n, boxes), width="stretch")
        with st.expander("Check column headings and row alignment"):
            st.image(
                highlight(content, n, boxes + [t["label"] for t in row["terms"].values()]),
                width="stretch",
            )
    elif len(sections) == 1:
        fields = sections[0]
        labels = {
            "type": "Facility type",
            "limit": "Limit as printed",
            "rate": "Rate",
            "maturity": "Maturity",
            "terms": "Covenants",
        }
        st.caption(
            "Bilingual facility schedule · amounts retain the reporting units of the source."
        )
        st.table(
            [
                {
                    "Field": name,
                    "Extracted text": fields.get(key, {}).get("text", "No supported cell"),
                }
                for key, name in labels.items()
            ]
        )
        st.image(
            highlight(
                content,
                n,
                [x for k, v in fields.items() if k in labels for x in (v["label"], v["bounds"])],
            ),
            width="stretch",
        )
    else:
        st.warning("No unique supported table. Inspect the source.")
    source(code, n)


def trace_view():
    """Trace the borrower and facility across the surrounding pages."""
    order = ["F17", "F13", "B11", "B25", "B27", "T07", "H08"]
    keys = order + sorted(set(TASKS) - set(order))

    def label(k):
        """Describe a request using its identifying scope."""
        return " · ".join([k] + [TASKS[k][x] for x in ("doc", "entity", "bank", "metric")])

    key = st.selectbox("Facility question", keys, format_func=label)
    q = TASKS[key]
    code = q["doc"]
    st.caption(
        "Try F17 for a page break, B25 and B27 for a shared bank, T07 for separate schedules or H08 for conflicting limits."
    )
    content = verified(code)
    if st.button("Trace facility with Qwen", type="primary"):
        st.session_state.pop("layout_reply", None)
        with st.spinner("Reading positions and checking the requested metric locally…"):
            start = perf_counter()
            opts = lookup(code, SOURCES[code]["sha256"])[key]
            result = evaluate(opts, q, lambda slots, target: worker().choose(slots, target))
            matches = [v for v in opts if v["metric"] == q["metric"]]
            st.session_state.layout_reply = (
                key,
                result,
                matches,
                round((perf_counter() - start) * 1000),
            )
    state = st.session_state.get("layout_reply")
    if not state or state[0] != key:
        st.info(
            "Check the actual borrower, reporting period and facility against the signed agreement before using any limit."
        )
        return
    _, result, matches, elapsed = state
    term = result["proposal"]
    if term:
        op = {">=": "≥", "<=": "≤"}.get(term["op"], term["op"])
        st.subheader(f"{q['metric']} {op} {term['value']}× · provisional")
        pages = sorted(
            {x["page"] for x in [term, term["subject"], term["bank"], term.get("related")] if x}
        )
        st.markdown(
            "**PDF evidence**  "
            + " → ".join(str(p) for p in pages)
            + "  ·  "
            + ("Table cells" if term["table"] else "Narrative")
        )
        if term.get("agreement"):
            st.markdown("**Agreement reference**  " + term["agreement"]["reference"])
        elif not term.get("related"):
            st.caption("Agreement ID unresolved. Verify the facility and scope before use.")
        if term.get("related"):
            st.info(
                "Possible facility match by lender and borrower. Confirm the facility ID and dates before linking the schedules."
            )
            show_box(content, code, "Related facility type", term["related"])
        a, b = st.columns(2, gap="large")
        with a:
            show_box(content, code, "Borrower context", term["subject"])
            if term.get("agreement"):
                show_box(content, code, "Agreement and creditor", term["agreement"])
            elif term["bank"]:
                show_box(content, code, "Creditor", term["bank"])
        with b:
            if term.get("year"):
                show_box(content, code, "Reporting column", term["year"])
            show_box(content, code, "Covenant", term)
            st.caption(
                "Verify the entire source row. A group label can cover several companies. Historic thresholds may have been amended or waived."
            )
            for p in pages:
                source(code, p)
        payload = dict(
            question=q,
            source=SOURCES[code],
            review="Provisional. Verify agreement, scope, date and amendment history.",
            result=result,
        )
        st.download_button(
            "Download evidence JSON",
            json.dumps(payload, indent=2, ensure_ascii=False),
            f"{code}-{key}.json",
            "application/json",
            on_click="ignore",
        )
    else:
        messages = {
            "missing": "No unique supported evidence. Check the creditor row and contractual definition.",
            "reader mismatch": "Qwen selected a different metric or returned an invalid choice. Inspect manually.",
            "multiple facilities": "Multiple possible facilities. Request a facility identifier.",
            "conflict": "Conflicting limits. Confirm the correct section and effective period.",
        }
        st.warning("Review held · " + messages[result["status"]])
        for r in matches[:4]:
            show_box(content, code, "Unresolved evidence", r)
        if not matches:
            source(code, 1)
    speed = f"Qwen {result['ms']} ms" if result["ms"] else "Qwen skipped"
    st.caption(
        f"{speed}  ·  {elapsed} ms including lookup and worker startup when needed  ·  text layer + coordinates"
    )


def render():
    """Display the layout review for the selected filing."""
    st.subheader("Trace a facility through the filing")
    st.caption(
        "Follow the same borrower, lender and facility across pages. Inspect the table headings before using an amount."
    )
    mode = st.radio(
        "Review mode",
        ["Facility trace", "Table inspector"],
        horizontal=True,
        label_visibility="collapsed",
    )
    try:
        if mode == "Table inspector":
            tables()
        else:
            trace_view()
    except FileNotFoundError:
        st.info("Install the verified filings locally to inspect evidence.")
        st.code("python scripts/fetch_filings.py --layout", language="bash")
    except (OSError, ValueError, RuntimeError, TimeoutError):
        st.warning("Review held. Check the verified PDF revision and local Qwen setup.")

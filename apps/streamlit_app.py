"""Analyst-facing Streamlit entry point. Start from the repository root."""

from copy import deepcopy
import atexit
import json
import sys
from html import escape
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from decimal import Decimal as D

from credit_review.assistance import extract_checked, reconcile
from credit_review.inference import LocalModel, interpreter
from credit_review.presentation import note, ratio
import filing_view
import hybrid_view
import scope_view
import layout_view
import advanced_view
import finance_view
import debt_view
import workflow_view
import intake_view
from review_controls import METHODS, reading_method, rate_control, scenario_result
import demo_view
import research_view
import reliability_view
from credit_review.service import LABELS, ROOT, Selection, analyze, load_cases

st.set_page_config(page_title="Credit review · Analyst workspace", page_icon="▥", layout="wide")


@st.cache_resource
def model():
    """Keep model loading lazy and share the worker across reruns."""
    worker = LocalModel()
    atexit.register(worker.close)
    return worker


def html(markup):
    """Render the application’s HTML fragment."""
    st.markdown(markup, unsafe_allow_html=True)


html("<style>" + Path(__file__).with_name("ui.css").read_text() + "</style>")


def open_view(title):
    """Select a sidebar destination for the next Streamlit rerun."""
    st.session_state.desk_page = title


initial = "Portfolio research" if st.query_params.get("start") == "research" else "Case review"
current = st.session_state.get("desk_page", initial)
with st.sidebar:
    st.html('<div class="brand">Credit review</div>')
    for title, entries in [
        ("Start here", ["Case review", "Upload statements", "Business demo"]),
        ("Financial analysis", ["Review desk", "Credit analysis", "Debt review"]),
        (
            "Document tools",
            ["PDF evidence", "Hybrid search", "Entity check", "Layout review", "Document AI"],
        ),
        ("Research", ["Portfolio research", "AI evaluation", "Clause lab"]),
    ]:
        if demo_view.PREVIEW:
            entries = [
                e
                for e in entries
                if e in {"Case review", "Business demo", "Portfolio research", "AI evaluation"}
            ]
        if not entries:
            continue
        st.html(f'<div class="eyebrow">{title}</div>')
        for entry in entries:
            st.button(
                entry,
                key="view_" + entry,
                width="stretch",
                type="primary" if entry == current else "tertiary",
                on_click=open_view,
                args=(entry,),
            )
    st.divider()
    demo_view.status()
    st.caption("Independent demonstration. Use public or fictional information only.")

if current == "Case review":
    workflow_view.render(model)
elif current == "Upload statements" and not demo_view.PREVIEW:
    intake_view.render()
elif current == "Business demo":
    demo_view.render()
elif current == "PDF evidence":
    filing_view.render(model)
elif current in (
    views := {
        "Credit analysis": finance_view,
        "Debt review": debt_view,
        "Hybrid search": hybrid_view,
        "Entity check": scope_view,
        "Layout review": layout_view,
        "Document AI": advanced_view,
    }
):
    views[current].render()
elif current == "Review desk":
    try:
        docs = load_cases()
    except (ValueError, KeyError, OSError):
        st.error("Evidence unavailable. Review paused.")
        st.stop()
    left, right = st.columns([1, 2.35], gap="large")
    with left:
        html('<div class="eyebrow">Compare fictional facilities</div>')
        c = st.radio(
            "Borrower",
            list(docs),
            index=list(docs).index(st.session_state.get("prior_borrower", "A")),
            key="desk_borrower",
            format_func=lambda x: docs[x]["borrower"],
        )
        st.session_state.prior_borrower = c
        options = {
            s["facility"]: s["lender"] + " · " + s["facility"]
            for s in docs[c]["clauses"]
            if s["signed"]
        }
        facility = st.radio(
            "Lender and facility", list(options), format_func=options.get, key="facility" + c
        )
        st.caption("Test 31 Dec 2025 / Review 1 Apr 2026")
        version = reading_method("desk_method")
        st.caption(
            f"{METHODS[version]} selected. Compare the signed clause with an optional local reading."
        )
        ready = interpreter() is not None
        run = st.button(
            "Verify signed term",
            type="primary",
            width="stretch",
            disabled=not ready or st.session_state.get("drill", False),
        )
        if not ready:
            st.caption("Rules only. Install the optional local model following the README.")
        with st.expander("Service checks"):
            drill = st.toggle("Simulate model outage", key="drill")
            st.caption("Clear the extraction and test the rules fallback without starting Qwen.")
    with right:
        finding = st.container()
        if c == "A":
            bp = rate_control("desk_rate", 50, facility=True)
        else:
            bp = 0
        out = analyze(
            Selection(case=c, facility=facility, bp=bp, mode="outage_drill" if drill else "rules")
        )
        scope = (c, facility, version)
        if st.session_state.get("scope") != scope or drill:
            st.session_state.pop("trace", None)
            st.session_state.scope = scope
        if run and not drill:
            with st.spinner("Reading the signed term locally…", show_time=True):
                st.session_state.trace = extract_checked(out["packet"], version, model())
        trace = st.session_state.get("trace")
        if trace:
            out = reconcile(out, trace)
        d, r = out["packet"], out["result"]
        s = next(x for x in d["clauses"] if x["ref"] == r["ref"])
        f = d["facts"]
        a = r["action"]
        with finding:
            if drill:
                st.warning("Simulated model outage · Rules only. No model request sent.")
            html(f"""<div class="bar"><div><div class="eyebrow">{d["lender"]} &nbsp; / &nbsp; {facility}</div>
            <h1>{d["borrower"]}</h1></div><span class="tag {a}">{LABELS[a]}</span></div>""")
            if trace and out["fallback"]:
                st.warning(out["fallback"] + " · Rules only. Check the agreement manually.")
            if trace and "response" in trace:
                if not out["fallback"]:
                    html(
                        f'<div class="verified"><b>Signed term verified</b> &nbsp; {r["ref"]} · DSCR {escape(r["op"])} {r["limit"]}× &nbsp; / &nbsp; {trace["ms"] / 1000:.2f} s generation · {trace["total_ms"] / 1000:.2f} s worker</div>'
                    )
                with st.expander(
                    "Model trace · " + ("New extraction" if run else "Retained extraction")
                ):
                    st.caption("Reading used / " + trace["mode"])
                    st.text(s["ref"] + "  •  " + s["term"])
                    if "prior" in trace:
                        st.caption("E5 rejected · first attempt")
                        st.code(trace["prior"]["response"], language="json")
                        st.caption("E6 retry · times and tokens below include both attempts")
                    st.code(trace["response"], language="json")
                    st.caption(
                        f"Qwen3-VL-2B-Instruct · {trace['device'].upper()} · {trace['inputs']} input / {trace['outputs']} output tokens · {'cold start' if trace['cold'] else 'warm worker'}"
                    )
                    st.caption(
                        "The source ID, operator and decimal must match the signed term. A rate change reuses this extraction and recalculates the scenario."
                    )
            elif not drill and not trace:
                st.caption("Rules preview. Select Verify signed term for a second reading.")
            parts = [
                ("Current DSCR", ratio(r["actual"])),
                ("Minimum · " + r["ref"], ratio(r["limit"])),
                ("Headroom", ratio(r.get("margin"), True)),
            ]
            html(
                '<div class="metrics">'
                + "".join(f"<div><small>{k}</small><strong>{v}</strong></div>" for k, v in parts)
                + "</div>"
            )
            html(f'<div class="advice {a}"><b>Analyst follow-up</b> &nbsp; {r["follow"]}</div>')
        if c == "A":
            st.write(
                f"Loan rate **9.00% → {D(r['rate']):.2f}%**. Additional annual interest **IDR {r['extra']} million**. Projected DSCR **{ratio(r['projected'])}**."
            )
            scenario_result(d, r)
        else:
            st.caption("Rate test withheld. Request the reset schedule and matching financials.")
        if c == "B":
            st.caption(
                "The receipt letter only confirms delivery. Use the selected lender’s terms for this review."
            )
        if c == "C":
            st.caption(
                "Group accounts cannot establish standalone coverage. An unsigned amendment and document instructions have no authority."
            )
        html('<div class="eyebrow ev">Source evidence</div>')
        html(
            f"""<div class="evidence"><b>{s["ref"]} &nbsp; Agreement</b><span>{d["lender"]} · {facility} · {s["scope"]}<br>{escape(s["term"])} &nbsp; DSCR = {s["formula"]}.</span></div>"""
        )
        if r["actual"]:
            detail = " &nbsp; · &nbsp; ".join(
                k.title() + " " + format(int(v), ",") for k, v in f["values"].items()
            )
        else:
            detail = "Consolidated accounts only. Figures excluded from this test."
        html(
            f"""<div class="evidence"><b>F1 &nbsp; Financials</b><span>{f["borrower"]} · {f["scope"]} · IDR million<br>{detail}</span></div>"""
        )
        if c == "B":
            other = next(x for x in d["clauses"] if x["ref"] != s["ref"])
            st.caption(
                f"Excluded {other['ref']} · {other['lender']} ({other['facility']}) applies to a different facility."
            )
        with st.expander("Calculation trail and source details"):
            if r["actual"]:
                st.write(
                    f"Current coverage = {r['numerator']} / {r['denominator']} = {ratio(r['actual'])}."
                )
            if c == "A":
                st.write(
                    f"R1 · Average balance 10,000 × {bp}/10,000 = {r['extra']} additional interest. Projected service {r['projected_service']} (IDR million)."
                )
            st.json(d, expanded=False)
        st.download_button(
            "Download review note",
            note(out),
            file_name=facility + "-review.txt",
            mime="text/plain",
            type="secondary",
        )
        st.caption("One covenant per review · Analyst confirmation required")
elif current == "Clause lab":
    docs = load_cases()
    ready = interpreter() is not None
    drill = False
    st.subheader("Test the extraction before trusting a ratio")
    st.write(
        "Try a synthetic variation of ND-1. The sample replaces one line in a separate copy. The review desk and its export stay unchanged."
    )
    variations = {
        "Percentage": "Annual DSCR must be at least 125%.",
        "Strict boundary": "Annual DSCR must be strictly above 1.30x.",
        "Inclusive boundary": "Coverage at or above 1.30x.",
        "Multiple limits": "Minimum 1.18x and maximum 1.60x.",
    }
    col1, col2 = st.columns([1, 1.5], gap="large")
    with col1:
        name = st.radio("Clause variation", list(variations))
        term = variations[name]
        st.info("S1 · " + term)
        probe = st.button("Test with Qwen", type="primary", disabled=not ready or drill)
        st.caption("Auto mode · Local inference · No uploads")
    with col2:
        specimen = deepcopy(docs["A"])
        specimen["clauses"][0]["term"] = term
        if drill or st.session_state.get("sample") != name:
            st.session_state.pop("test_trace", None)
            st.session_state.sample = name
        if probe and not drill:
            with st.spinner("Checking the proposed limit…", show_time=True):
                st.session_state.test_trace = extract_checked(specimen, "Auto", model())
        sample_trace = st.session_state.get("test_trace")
        if sample_trace:
            for attempt in ([sample_trace["prior"]] if "prior" in sample_trace else []) + [
                sample_trace
            ]:
                if "response" in attempt:
                    st.caption(attempt["mode"] + " · model output")
                    st.code(attempt["response"], language="json")
            checked = reconcile(dict(packet=specimen, request={"bp": 0}), sample_trace)
            if checked.get("fallback"):
                st.warning(
                    checked["fallback"]
                    + " · Calculation withheld in the lab. Resolve the term manually."
                )
            else:
                res = checked["result"]
                st.success(f"Verified limit · DSCR {res['op']} {res['limit']}×")
                st.write(f"Actual {ratio(res['actual'])} · {LABELS[res['action']]}")
            if "ms" in sample_trace:
                st.caption(
                    f"Total generation {sample_trace['ms'] / 1000:.2f} s · {sample_trace['inputs']} input and {sample_trace['outputs']} output tokens."
                )
        else:
            st.markdown("**What to look for**")
            st.write(
                "At 1.300×, equality passes an inclusive minimum and fails a strict one. Two different limits require a manual check. A percentage must be converted to a ratio before comparison."
            )
elif current == "Portfolio research":
    research_view.render(open_view)
elif current == "AI evaluation":
    reliability_view.benchmark()
    debt_view.benchmark()
    finance_view.benchmark()
    advanced_view.benchmark()
    layout_view.benchmark()
    scope_view.benchmark()
    hybrid_view.benchmark()
    filing_view.benchmark()
    st.divider()
    st.subheader("Can Qwen extract the signed condition?")
    st.caption(
        "E5 is the standard reading. E6 adds unit and limit checks. Auto retries eligible mismatches once."
    )
    st.write(
        "Each set includes 10 critical cases and one eligible term per case. Rejections count as missed actions."
    )
    final = json.loads((ROOT / "reports/fresh-Auto-extended.json").read_text())
    st.markdown("**Set B · 30 further reviews after freezing Auto**")
    boxes = st.columns(4)
    for box, label, value in zip(
        boxes,
        ["Exact extractions", "Verified actions", "Escalations found", "Worker p95"],
        ["28 / 30", "25 / 30", "10 / 12", f"{final['worker_p95'] / 1000:.2f} s"],
        strict=True,
    ):
        box.metric(label, value)
    st.warning(
        "Five proposals required manual checks, including two critical escalations. Rules alone matched 26 actions. No incorrect continuation passed verification."
    )
    st.caption(
        "E5 alone verified 24. Auto retried twice and recovered one. Four phrases exceeded the verifier’s vocabulary. Both sets share an author and template."
    )
    st.markdown("**Set A · 30 new synthetic reviews used for comparison and tuning**")
    rows = []
    for suffix in ["E5", "E5-extended", "E6", "E6-extended", "Auto-extended"]:
        entry = json.loads((ROOT / f"reports/new-{suffix}.json").read_text())
        counts = entry["counts"]
        rows.append(
            {
                "Prompt": entry["model"],
                "Verifier": entry["verifier"],
                "Exact triples": counts["exact"],
                "Verified correct": counts["correct"],
                "Critical rejections": counts["critical_rejected"],
                "Macro F1": entry["macro_f1"],
                "p95 (s)": entry["p95_ms"] / 1000,
            }
        )
    st.table(rows)
    st.caption(
        "E5 with the original verifier was evaluated first. All changes reuse these cases after error analysis. Auto retried 2 cases with E6. Generation times include retries and exclude loading."
    )
    st.info(
        "Two E5 errors involved a percentage and a leverage cap. The original verifier also read ‘at or above’ as strictly above. The revised rules alone match all 30 actions after tuning."
    )
    stats = json.loads((ROOT / "reports/metrics.json").read_text())
    st.markdown("#### Earlier experiments · different cases")
    for split, title in [("dev", "Development"), ("holdout", "Reserved test")]:
        file = ROOT / f"reports/{split}.json"
        if file.exists():
            scores = json.loads(file.read_text())
            st.markdown("**" + title + " · first attempts**")
            st.table(
                [
                    {
                        "Method": {"E0": "Rules", "E1": "Local Qwen · A", "E2": "Local Qwen · B"}[
                            m
                        ],
                        "Correct actions": f"{x['correct']} / {x['total']}",
                        "Rejected": x["failed"],
                        "p50 (ms)": x["p50_ms"],
                        "p95 (ms)": x["p95_ms"],
                    }
                    for m, x in scores.items()
                ]
            )
    st.caption(
        "Frozen v1.0 benchmark. Separate phrase probe: rules 7/12, E5 9/12. The older test used a different case mix and extraction task."
    )
    st.markdown("**Failure analysis · Development case E**")
    st.write(
        "The covenant sets a maximum of 2.50×. Both prompts read it as a minimum. That would reverse the check for a 2.40× ratio. The validator rejected both proposals and retained the rules workflow."
    )
    st.write(
        "Recorded offline experiments. The model proposes a source, operator and threshold. The validator rejects mismatches before calculation. These synthetic tests do not estimate bank productivity or credit losses."
    )

    with st.expander("Prompt optimization · Development only"):
        st.write(
            "E1 requested a source, operator and value. E2 added checks for timing and identity. E3 added five examples. E4 and E5 first selected the heading with rules. E5 clarified the JSON format. E3–E5 were excluded from the original reserved test. E4 emitted objects where arrays were required."
        )
        st.table(
            [
                {
                    "Prompt": m,
                    "Exact triples": z["raw"]["correct_triple"],
                    "Total": z["raw"]["attempted"],
                    "F1": z["raw"]["f1"],
                    "Input tokens": z["raw"]["input_tokens"],
                    "p95 (ms)": z["raw"]["p95_ms"],
                }
                for m, z in stats["dev"].items()
                if z["raw"]
            ]
        )

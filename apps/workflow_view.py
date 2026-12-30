"""Guided monitoring review. Session state belongs to one facility or filing."""

import atexit
from decimal import Decimal
from review_controls import METHODS, rate_control, reading_method, scenario_result
from html import escape
import streamlit as st
import debt_view
import demo_view
import reliability_view
import finance_view
from credit_review.workflow import case as flow, reader
from credit_review.service import LABELS, ROOT, load_cases
from credit_review.presentation import ratio
from credit_review.debt.capacity import historical

STEPS = ("Overview", "Financials", "Terms", "Scenario", "Handoff")
UNAVAILABLE = (ValueError, RuntimeError, TimeoutError, OSError, ImportError)
INPUTS = {
    "debt": "Interest-bearing debt",
    "floating": "Unhedged floating debt",
    "principal": "Scheduled principal",
    "cash_interest": "Cash interest due",
    "cfads": "Cash available for debt service",
    "expense": "Interest expense",
    "da": "Depreciation and amortization",
}


@st.cache_resource
def ranker():
    """Reuse the optional passage ranker across searches."""
    obj = reader.PassageWorker()
    atexit.register(obj.close)
    return obj


def numbers(*pairs):
    """Show comparable figures in the same row."""
    st.html(
        '<div class="metrics">'
        + "".join(
            f"<div><small>{escape(k)}</small><strong>{escape(v)}</strong></div>" for k, v in pairs
        )
        + "</div>"
    )


def overview(s):
    """Present the current finding before any hypothetical stress result."""
    _, items = flow.followup(s)
    if s["public"]:
        c = s["case"]
        f = c["finance"]
        d = c["debt"]

        def money(k):
            """Format a balance using the selected source field."""
            row = f["result"]["fields"].get(k)
            return debt_view.fmt(row["values"][0] if row else None)

        numbers(
            ("Net profit", money("profit")),
            ("Operating cash flow", money("cfo")),
            ("Bank payments ≤ 1 year", debt_view.fmt(d["summary"]["due"])),
        )
        st.caption(
            "Selected consolidated figures. Bank payments may include interest or cover only part of the debt. Held means unavailable."
        )
        fields = f["result"]["fields"]
        if all(k in fields for k in ("profit", "cfo")):
            p, q = map(int, fields["profit"]["values"])
            x, y = map(int, fields["cfo"]["values"])
            if p > q > 0 and x < y and y > 0:
                st.html(
                    f'<div class="advice request"><b>Cash conversion</b> &nbsp; · &nbsp; Profit rose {(p - q) / q:.1%} while operating cash fell {(y - x) / y:.1%}. Check collections and working capital before projecting debt service.</div>'
                )
        st.markdown("#### Evidence coverage")
        st.write(
            f"{len(f['result']['fields'])} financial rows · {len(reader.evidence(c)) - len(f['result']['fields'])} debt and note rows · {f['checks']['state']}"
        )
        st.caption(f"[Original filing]({c['source']['url']}) / {c['source']['pages']} pages")
        with st.expander("File verification"):
            st.caption(f"SHA-256 {c['source']['sha256']} / Read time {c['ms']:,} ms")
        reliability_view.coverage_note(d)
        st.warning("Contract test withheld. The public filing alone cannot establish compliance.")
    else:
        r = flow.contract(s)["result"]
        numbers(
            ("Current DSCR", ratio(r["actual"])),
            ("Signed minimum", ratio(r["limit"])),
            ("Headroom", ratio(r.get("margin"), True)),
        )
        st.caption(
            "Debt service coverage ratio (DSCR) compares available cash with scheduled principal and interest. Headroom is the difference from the signed minimum."
        )
        st.markdown("#### Current finding")
        if r["actual"] is not None:
            margin = Decimal(r["numerator"]) - Decimal(r["limit"]) * Decimal(r["denominator"])
            side = "above" if margin >= 0 else "below"
            st.write(
                f"Available cash is **IDR {abs(margin):,.2f} million {side}** the amount required by the signed covenant."
            )
        if r["actual"] is None:
            st.warning(
                "Entity mismatch. The available group figures cannot support this standalone test."
            )
        elif r["action"] == "escalate":
            st.error(
                "Coverage is below this facility’s minimum. Escalate the finding even if a waiver is claimed."
            )
        else:
            st.write("The current test is met. Review each remaining facility separately.")
        if r.get("projected"):
            short = r["stress"] == "shortfall"
            projected = (
                "below" if short else "at" if Decimal(r["projected_cash_margin"]) == 0 else "above"
            )
            color = "request" if projected != "above" else "continue"
            st.html(
                f'<div class="advice {color}"><b>Loan rate scenario (+{s["bp"]} bp)</b> Projected DSCR is {ratio(r["projected"])}, {projected} the minimum. Adjust the rate in Scenario.</div>'
            )
    st.markdown("#### Next checks")
    for x in items:
        st.markdown("- " + x)
    st.caption(
        "Use Financials to inspect the source figures. Complete each section before downloading the memo."
    )


def financials(s, uid):
    """Inspect signed inputs or reported figures according to the source."""
    if not s["public"]:
        p = flow.contract(s)
        f = p["packet"]["facts"]
        st.subheader("Repayment evidence")
        st.write(
            f"{f['ref']} · p. {f['page']} · {f['borrower']} · {f['scope']} · {f['period']} · {f['units']}"
        )
        if not p["result"]["actual"]:
            st.warning(
                "Scope mismatch. Request borrower-only accounts and a matching schedule. DSCR withheld."
            )
            return
        values = f["values"]
        numbers(
            *[
                (label, debt_view.fmt(values[k]))
                for k, label in (
                    ("cash", "Available cash"),
                    ("principal", "Principal due"),
                    ("interest", "Interest due"),
                )
            ]
        )
        r = p["result"]
        st.write(
            f"Cash available ÷ (principal + interest) = {r['numerator']} ÷ {r['denominator']} = **{ratio(r['actual'])}**"
        )
        st.caption(
            "Confirm the definition of available cash in the signed term before relying on coverage."
        )
        return
    c = s["case"]
    f = c["finance"]
    rows = reader.evidence(c)
    if rows:

        def label(k):
            """Describe an evidence option for the financial review."""
            group, name = k.split(".")
            names = finance_view.NAMES if group == "F" else debt_view.LABELS
            return f"{names.get(name, name)} · p. {rows[k]['page']} · {'Financials' if group == 'F' else 'Debt'}"

        with st.expander("Inspect source evidence", expanded=False):
            key = st.selectbox("Trace an amount", list(rows), format_func=label, key=uid + "_trace")
            st.write(
                f"FY2025 · **{rows[key]['value']:,}** · [Open original page]({c['source']['url']}#page={rows[key]['page']})"
            )
            if rows[key].get("method"):
                st.caption(
                    "Section context · " + " → ".join([*rows[key]["context"], rows[key]["label"]])
                )
            for im in reader.preview(c, key):
                st.image(im, width="stretch")
    reliability_view.evidence(s)
    if f["result"]["basis"] and f["result"]["fields"]:
        st.subheader("Financial performance")
        finance_view.history(f)
        if flow.facts(f["result"], f["checks"]):
            if not demo_view.PREVIEW and st.button("Prioritize findings with Qwen"):
                try:
                    with st.spinner("Ranking verified findings locally…"):
                        flow.change(s, ai=flow.model_check(s, finance_view.worker()))
                except UNAVAILABLE:
                    flow.change(s, ai=None)
                    st.warning("Local model unavailable. Using standard evidence order.")
            if a := s.get("ai"):
                status = "Order accepted" if a["accepted"] else "Standard order restored"
                st.caption(
                    f"Qwen · {status} · {a['elapsed_ms']} ms"
                    + (" · Risk priority adjusted" if a["adjusted"] else "")
                )
                st.text(a["text"])
    else:
        st.warning("Financial comparison held. Verify the statement, period and unit manually.")
    debt_rows = {k[2:]: v for k, v in rows.items() if k.startswith("D.")}
    if debt_rows:
        st.subheader("Borrowings and maturities")
        debt_view.summary(c["debt"], debt_rows)
    with st.expander("Manual scan review", expanded=not bool(rows)):
        n = st.number_input(
            "Scan page", 1, c["source"]["pages"], min(5, c["source"]["pages"]), key=uid + "_page"
        )
        if not demo_view.PREVIEW and st.button("Read page with Tesseract"):
            try:
                with st.spinner("Reading page locally…"):
                    result = reader.debt.scan(
                        reader.content(s["key"]), n, ROOT / ".local-models/ocr", 260
                    )
                    flow.change(s, scan=dict(result, code=s["key"], sha256=c["source"]["sha256"]))
            except UNAVAILABLE:
                st.warning("Check the local Tesseract setup and PDF.")
        if o := s.get("scan"):
            st.warning("OCR candidates excluded from all calculations.")
            st.markdown(
                f"[Original page {o['page']}]({c['source']['url']}#page={o['page']}) · {o['ms']} ms"
            )
            st.text("\n".join(o["rows"]) or "No OCR rows found.")


def terms(s, model, uid):
    """Check a signed condition or investigate leads in a public filing."""
    if not s["public"]:
        st.subheader("Which term applies?")
        if not demo_view.PREVIEW:
            method = reading_method(uid + "_method", s["reading"])
            if method != s["reading"]:
                flow.change(s, reading=method, trace=None)
            st.caption(
                f"{METHODS[method]} is selected. Run the optional local check to compare the source, operator and limit with the signed term."
            )
            if st.button("Verify signed term"):
                with st.spinner("Checking the signed condition locally…"):
                    flow.change(s, trace=flow.model_check(s, model()))
        out = flow.contract(s)
        p, r = out["packet"], out["result"]
        if out["fallback"]:
            st.warning(out["fallback"] + ". Rules retained for manual review.")
            if out["fallback"] == "Local model unavailable":
                st.caption(
                    "In the project Conda environment, verify the Qwen files before retrying."
                )
                st.code("python scripts/setup_models.py --only qwen --check")
        if "model_ms" in out:
            st.success("Signed term verified. The source, comparison and limit match.")
            with st.expander("Technical details"):
                st.caption(f"Qwen3-VL 2B / {out['actual_mode']} / {out['model_ms']} ms generation")
        elif not out["fallback"]:
            st.caption("Rule-based review. Check the signed wording below.")
        if p.get("waiver") == "receipt":
            st.info(
                "The lender acknowledged receipt of the accounts. That letter does not waive the covenant."
            )
        for row in sorted(p["clauses"], key=lambda row: row["ref"] != r["ref"]):
            match = row["ref"] == r["ref"]
            with st.container(border=True):
                title = "Applicable" if match else "Excluded"
                st.markdown(
                    f"**{title} · {row['ref']}** · {row['facility']} · {row['lender']} · {'Signed' if row['signed'] else 'Unsigned'}"
                )
                st.write(row["term"])
                st.caption(
                    f"{row['borrower']} · {row['scope']} · Effective {row['effective']} · p. {row['page']}"
                )
                if not match:
                    st.caption(
                        "Different facility. Use the selected lender’s agreement."
                        if row["signed"]
                        else "Unsigned amendment. Obtain the executed document before applying it."
                    )
                if match:
                    st.write(
                        f"{row['formula']} · Current {ratio(r['actual'])} · Required ≥ {ratio(r['limit'])}"
                    )
        st.caption(
            f"Test {p['test']} · Review {p['review']} · Verify any waiver against this precise obligation."
        )
        return
    if s["lookup"] is None:
        flow.change(s, lookup=reader.passages(s["key"]))
    st.subheader("Potential covenant disclosures")
    st.warning(
        "Search leads only. Verify borrower, lender, facility, effective dates and signed amendments. Contract test withheld."
    )
    if s["lookup"]["windows"] and not demo_view.PREVIEW and st.button("Rerank with MiniLM"):
        try:
            with st.spinner("Combining lexical and semantic search locally…"):
                flow.change(s, lookup=reader.passages(s["key"], ranker()))
        except UNAVAILABLE:
            st.warning("Reranker unavailable. Prior search retained.")
    z = s["lookup"]
    st.caption(f"{z['mode']} · {z['windows']} candidate passages · {z['ms']} ms")
    if not z["hits"]:
        st.info("No matching text found. Inspect the original notes and request the agreement.")
    for i, h in enumerate(z["hits"]):
        with st.expander(f"Rank {i + 1} · PDF page {h['page']}", expanded=i == 0):
            st.text(h["text"])
            st.markdown(f"[Inspect full page]({s['case']['source']['url']}#page={h['page']})")


def scenario(s, uid):
    """Keep a rate shock separate from the current covenant finding."""
    st.subheader("Rate sensitivity")
    if not s["public"]:
        if s["key"] != "ND-1":
            st.warning(
                "Rate test withheld. Request matched accounts, reset dates and repricing exposure."
            )
            return
        bp = rate_control(uid + "_shock", s["bp"], facility=True)
        flow.change(s, bp=bp)
        out = flow.contract(s)
        r, packet = out["result"], out["packet"]
        numbers(
            (
                "Loan rate",
                f"{Decimal(packet['pricing']['percent']):.2f}% → {Decimal(r['rate']):.2f}%",
            ),
            ("Extra interest, IDR million", f"{Decimal(r['extra']):,.2f}"),
            ("Current → projected DSCR", f"{ratio(r['actual'])} → {ratio(r['projected'])}"),
        )
        scenario_result(packet, r)
        return
    if not s["case"]["scale"]:
        st.warning("Scenario withheld. Confirm currency, period and printed unit first.")
        return
    bp = rate_control(uid + "_bp", s["bp"])
    d = s["case"]["debt"]
    split = d["details"].get("floating")
    if split:
        calc = historical(d["report"], d["details"], bp)
        st.info(
            f"Reported floating loans {split['value']:,} (p. {split['page']}) · Additional annual interest {calc['full_repricing']}. "
            + calc["assumption"]
        )
    else:
        st.caption("Reported floating balance unavailable. No automatic repricing estimate.")
    st.markdown("#### Separate repayment assumptions")
    st.caption(
        "Hypothetical annual amounts in printed units. Leave unknown values blank. Operating cash flow cannot substitute for facility-specific CFADS."
    )
    cols = st.columns(2)
    inputs = {
        k: cols[i % 2]
        .text_input(label, value=s["inputs"].get(k, ""), key=uid + "_" + k, max_chars=27)
        .strip()
        for i, (k, label) in enumerate(INPUTS.items())
    }
    flow.change(s, inputs=inputs, bp=bp)
    try:
        v = flow.scenarios(s)["calculator"]
    except ValueError as e:
        st.error(str(e) + ". Correct inputs before handoff.")
        return
    numbers(
        ("Assumed DSCR", ratio(v["dscr"])),
        ("Stressed DSCR", ratio(v["stressed_dscr"])),
        ("Additional interest", debt_view.fmt(v["increment"])),
    )
    st.write(
        f"Interest coverage {ratio(v['icr'])} → {ratio(v['stressed_icr'])} · EBITDA proxy {debt_view.fmt(v['ebitda'])}"
    )
    st.caption(
        "DSCR = CFADS ÷ (principal + cash interest). The shock applies to entered unhedged floating debt. Interest coverage uses reported pretax profit plus assumed expense, divided by interest expense. Missing inputs stay withheld."
    )


def handoff(s, uid):
    """Block premature exports and require explicit analyst confirmation."""
    st.subheader("Review memo")
    missing = [k for k in STEPS[:-1] if k not in s["visit"]]
    if missing:
        st.info("Visit these sections before handoff · " + ", ".join(missing))

        def resume():
            """Return the reviewer to the first incomplete section."""
            st.session_state[uid + "_step"] = missing[0]

        st.button("Resume at " + missing[0], on_click=resume, type="primary")
        return
    try:
        flow.validate(s)
    except ValueError as exc:
        st.error(f"Handoff blocked · {exc}. Check evidence and scenario inputs.")
        return
    st.caption(
        "Check the memo against the evidence. Return to any section to correct assumptions before confirming."
    )
    with st.container(border=True):
        st.text(flow.summary_text(s))
    flow.change(
        s,
        comment=st.text_area(
            "Analyst comment",
            s["comment"],
            key=uid + "_comment",
            max_chars=1500,
            help="Use public or fictional information only. Apply edits before confirming.",
        ),
    )
    s["reviewed"] = st.checkbox(
        "I reviewed the sources, limitations and assumptions.",
        key=f"{uid}_confirm_{s.get('revision', 0)}",
        value=s["reviewed"],
    )
    if s["reviewed"]:
        txt, js = flow.package(s)
        a, b = st.columns(2)
        a.download_button(
            "Download memo",
            txt,
            s["key"] + "-memo.txt",
            "text/plain",
            on_click="ignore",
            type="primary",
            width="stretch",
        )
        b.download_button(
            "Download review JSON",
            js,
            s["key"] + "-review.json",
            "application/json",
            on_click="ignore",
            width="stretch",
        )
    st.caption(
        "Local handoff for independent review. No credit approval, automatic transmission or permanent storage."
    )


def confirm_switch(state, key):
    """Protect manual edits, including when a demo reopens the same facility."""
    current = state.get("work_record")
    if not current:
        return True
    base = 100 if current["public"] else 50 if current["key"] == "ND-1" else 0
    if not (current["comment"] or any(current["inputs"].values()) or current["bp"] != base):
        return True

    def keep():
        """Restore the active selector before Streamlit creates it again."""
        state.wf_selected = current["key"]
        state.pop("restart_key", None)

    st.warning(
        f"Opening {key} replaces your {current['key']} draft. Download the memo first if you need to keep your changes."
    )
    with st.container(horizontal=True):
        st.button("Keep current draft", type="primary", on_click=keep)
        return st.button("Discard draft and open " + key)


def render(model):
    """Route the selected file through the five stages of a single draft."""
    docs = load_cases()
    labels = {}
    for k, c in flow.SYNTH.items():
        p = docs[c]
        lender = next(x["lender"] for x in p["clauses"] if x["facility"] == k)
        labels[k] = f"{k} · {p['borrower']} · {lender}"
    for k in demo_view.available() if demo_view.PREVIEW else sorted(flow.PUBLIC):
        status = "" if reader.path(k).is_file() else " (PDF required)"
        labels[k] = f"{k} · {flow.PUBLIC[k].get('sector', 'Public filing')} · FY2025{status}"
    state = st.session_state
    keys = list(labels)
    if demo_view.PREVIEW:
        st.caption(
            "Local demo · Deterministic calculations · AI evaluation shows recorded experiments"
        )
    if not demo_view.PREVIEW:
        sample, upload = st.columns([3, 1], vertical_alignment="bottom")

        def open_intake():
            st.session_state.desk_page = "Upload statements"

        upload.button("Upload PDF", on_click=open_intake, width="stretch")
    else:
        sample = st
    key = sample.selectbox(
        "Review file",
        keys,
        index=keys.index(state["selected_file"]) if state.get("selected_file") in keys else 0,
        format_func=labels.get,
        key="wf_selected",
        help=f"Four synthetic facilities and {len(keys) - 4} public reports. Switching files discards the current draft.",
    )
    restart = state.get("restart_key") == key
    if not restart:
        state.pop("restart_key", None)
    if restart or state.get("selected_file") != key or "work_record" not in state:
        if not confirm_switch(state, key):
            return
        try:
            with st.spinner("Checking source and aligning financial statements with debt notes…"):
                draft = flow.new(key)
            state.pop("restart_key", None)
            state.work_record = draft
            state.selected_file = key
            state.wf_id = state.get("wf_id", 0) + 1
        except UNAVAILABLE:
            st.error(
                "File unavailable or inconsistent. Review paused. Restore and verify the original PDF."
            )
            if key in flow.PUBLIC:
                st.code(
                    "python scripts/fetch_filings.py --" + flow.PUBLIC[key]["folder"] + " " + key
                )
            if "work_record" in state:
                state.pop("restart_key", None)
                st.info("Your previous draft is still available. Select it again to resume.")
            return
    s = state.work_record
    s.setdefault("reading", "Auto")  # Keep drafts opened before the method selector was added.
    if s.get("comment") or s["reviewed"] or any(s["inputs"].values()):
        st.caption(
            "Download your memo before switching files. This draft stays in the current session only."
        )
    uid = "wf_" + str(state.wf_id)
    action = flow.followup(s)[0]
    if s["public"]:
        title = key + " · " + flow.PUBLIC[key].get("sector", "Financial statements")
        scale = s["case"]["scale"]
        detail = "FY2025 · Consolidated · " + (f"IDR × {scale:,}" if scale else "Units unverified")
        kind = "Public filing"
    else:
        out = flow.contract(s)
        p = out["packet"]
        title = p["borrower"]
        kind = "Synthetic facility"
        detail = f"{p['lender']} · {key} · Standalone · Test 31 Dec 2025"
    st.html(
        f'<div class="cover"><div class="wfrow"><small>Case review / {kind}</small><span class="tag {action}">{LABELS[action]}</span></div><h2>{escape(title)}</h2><div class="sub">{escape(detail)}</div></div>'
    )
    nav = uid + "_step"
    step = st.segmented_control(
        "Review section",
        STEPS,
        default=s.get("stage", "Overview"),
        key=nav,
        required=True,
        width="stretch",
        label_visibility="collapsed",
    )
    s["stage"] = step
    try:
        if step == "Overview":
            overview(s)
        elif step == "Financials":
            financials(s, uid)
        elif step == "Terms":
            terms(s, model, uid)
        elif step == "Scenario":
            scenario(s, uid)
        else:
            handoff(s, uid)
    except UNAVAILABLE:
        st.error(
            "Unable to verify this section. Check the source and local setup before continuing."
        )
        return
    if step not in s["visit"]:
        s["visit"].append(step)

    def move(target):
        """Change the active section without discarding the case."""
        state[nav] = target

    i = STEPS.index(step)
    a, b = st.columns([1, 1])
    a.caption(
        f"Step {i + 1} of 5 · {len(set(s['visit']) & set(STEPS[:-1]))}/4 review sections visited"
    )
    if i < 4:
        b.button(
            "Next · " + STEPS[i + 1],
            type="primary",
            width="stretch",
            on_click=move,
            args=(STEPS[i + 1],),
        )
    else:
        b.button("Return to overview", width="stretch", on_click=move, args=(STEPS[0],))

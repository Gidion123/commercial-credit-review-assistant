"""Workstation review for one private, session-scoped upload draft."""

from html import escape
import streamlit as st
import re
from hashlib import sha256

import finance_view
from review_controls import rate_control
from credit_review.intake import review
from credit_review.intake.files import process
from credit_review.debt.capacity import stress


def start():
    """Collect the statement and optional agreement before doing any PDF work."""
    st.title("Upload financial statements")
    st.caption("1. Upload  /  2. Verify figures  /  3. Analyze  /  4. Review memo")
    st.write(
        "Review a company outside the sample library. Start with a two-year annual statement ending in December."
    )
    st.caption(
        "Use public or fictional PDFs only. Files are processed on the Streamlit host. Each file can be up to 30 MB and 350 pages."
    )
    with st.form("intake_files"):
        statement = st.file_uploader("Financial statements", type=["pdf"], max_upload_size=30)
        agreement = st.file_uploader("Loan agreement (optional)", type=["pdf"], max_upload_size=30)
        submit = st.form_submit_button("Read statements", type="primary")
    st.caption(
        "Text and table positions provide the first reading. For image PDFs, use the page viewer to inspect OCR suggestions. An agreement adds search leads for manual review."
    )
    if not submit:
        return
    if statement is None:
        st.warning("Choose the financial statement PDF first.")
        return
    try:
        with st.spinner("Locating statements, years and comparative amounts…", show_time=True):
            raw = statement.getvalue()
            source = process(raw)
            if source["kind"] == "Unrecognized document":
                st.warning(
                    "No financial statement identified. Select an annual report or a statement PDF."
                )
                return
            second = agreement.getvalue() if agreement else None
            if second == raw:
                raise ValueError(
                    "The agreement duplicates the financial statement. Remove it or choose a separate agreement."
                )
            terms = process(second, "agreement") if second is not None else None
    except ValueError as error:
        st.error(str(error))
        return
    st.session_state.intake = dict(
        source=source,
        raw=raw,
        agreement=terms,
        second=second,
        draft=review.initial(source),
        stage="Verify",
        inputs={"bps": 50},
        comment="",
        revision=0,
    )
    st.rerun()


def page_view(s):
    """Read a physical page on demand. Keep only the current preview and OCR result."""
    docs = ["Statement"] + (["Agreement"] if s["agreement"] else [])
    label = st.selectbox("Document", docs) if len(docs) > 1 else docs[0]
    doc, raw = (s["source"], s["raw"]) if label == "Statement" else (s["agreement"], s["second"])
    choices = sorted(
        {v["page"] for v in doc["fields"].values()} | {r["page"] for r in doc["leads"]}
    )
    page = st.number_input(
        "PDF page", 1, doc["pages"], choices[0] if choices else 1, key="intake_page_" + label
    )
    token = (label, page)
    try:
        if s.get("preview") != token:
            s["image"] = process(raw, "preview", page, digest=doc["sha256"])
            s["preview"] = token
            s["ocr"] = doc.get("ocr_first") if page == 1 else None
        st.image(s["image"], width="stretch")
        if st.button("Read page with OCR"):
            with st.spinner("Reading this page locally…"):
                s["ocr"] = process(raw, "ocr", page, digest=doc["sha256"])["text"]
        if s.get("ocr") is not None:
            st.caption(
                "OCR suggestions only. Compare with the original before typing a correction."
            )
            st.text(s["ocr"] or "No text recognized.")
    except ValueError as exc:
        st.warning(str(exc))


def verify(s):
    """Keep proposed and verified values separate and revoke the old analysis on edits."""
    source = s["source"]
    d = s["draft"]
    st.subheader("Verify the source figures")
    st.caption(
        f"{source['kind']} / {source['pages']} pages / {source['ms'] / 1000:.2f} s for extraction"
    )
    missing = [
        label
        for key, label in review.NAMES.items()
        if key not in source["fields"] and not all(d["rows"][key])
    ]
    if missing:
        st.warning(
            "Not extracted: "
            + ", ".join(missing)
            + ". Enter a verified pair with its page or leave all three boxes blank."
        )
    if not source["basis"]:
        st.warning(
            "No reliable annual columns found. Only continue with two comparable December year ends. For interim reports, request the annual statements."
        )
    if source["kind"] == "Scan or image PDF":
        st.info(
            "This file needs manual entry. Open the source viewer for page images and local OCR."
        )
    with st.expander("Inspect PDF pages and OCR", expanded=source["kind"] == "Scan or image PDF"):
        st.caption(
            "Use physical page numbers from the PDF viewer. Table rows below show the suggested pages."
        )
        page_view(s)
    st.caption(
        "Values must use one reporting perimeter, currency and printed unit across both years."
    )
    a, b = st.columns([3, 1])
    d["issuer"] = a.text_input(
        "Reporting company", d["issuer"], max_chars=140, key="intake_company"
    )
    d["year"] = b.text_input("Latest year", d["year"], max_chars=4, key="intake_year")
    a, b, c = st.columns(3)
    for col, key, label, options in [
        (a, "scope", "Reporting scope", ["Unconfirmed", "Consolidated", "Standalone"]),
        (b, "currency", "Currency", [None, "IDR", "USD"]),
        (c, "scale", "Printed units", [None, *review.SCALES]),
    ]:
        d[key] = col.selectbox(
            label,
            options,
            index=options.index(d[key]),
            format_func=lambda v: review.SCALES.get(v, v or "Confirm"),
            key="intake_" + key,
        )
    st.markdown("#### Reported amounts")
    if re.fullmatch(r"20[0-3][0-9]", d["year"]):
        st.write(f"Latest **{d['year']}** / Prior **{int(d['year']) - 1}**")
    if not d["currency"] or not d["scale"] or d["scope"] == "Unconfirmed":
        st.info(
            "Confirm the currency, printed units and reporting scope in the header before analysis."
        )
    st.caption(
        "Use whole amounts. Commas may separate groups of three digits. Use a minus sign for losses. A missing figure is different from zero."
    )
    for key, label in review.NAMES.items():
        row = d["rows"][key]
        cols = st.columns([2, 2, 1])
        for j, title in enumerate(("latest", "prior", "page")):
            display = row[j]
            if j < 2 and re.fullmatch(r"-?[0-9]{1,19}", display):
                display = f"{int(display):,}"
            value = cols[j].text_input(
                f"{label} · {title}",
                display,
                key=f"intake_{key}_{j}",
                max_chars=3 if j == 2 else 27,
            )
            row[j] = (
                value.replace(",", "")
                if j < 2 and re.fullmatch(r"-?[0-9]{1,3}(?:,[0-9]{3})+", value)
                else value
            )
    if d != review.initial(source):
        st.caption("The export will retain the original suggestions alongside your changes.")
    accepted = st.checkbox(
        "I checked the issuer, annual periods, units, figures and source pages.",
        key="intake_verify_" + str(s["revision"]) + sha256(str(d).encode()).hexdigest(),
    )
    if s.get("record"):
        st.caption("Changing a confirmed figure clears the previous scenario and comment.")
    if st.button("Analyze verified figures", type="primary", disabled=not accepted):
        try:
            record = review.validate(source, d)
            periods = review.assess(record)
        except ValueError as exc:
            st.error(str(exc))
            return
        if s.get("record") and record != s["record"]:
            s.update(inputs={"bps": 50}, comment="")
        s.update(record=record, periods=periods, summary=review.narrative(record), stage="Analysis")
        st.rerun()


def leads(s):
    """Keep contract language outside the financial calculations."""
    st.subheader("Covenant evidence")
    st.warning(
        "Compliance withheld. Check the legal borrower, lender, facility, dates, signed amendments and waivers."
    )
    for label, key in (("Statement", "source"), ("Agreement", "agreement")):
        doc = s.get(key)
        if not doc:
            continue
        with st.expander(f"{label} / {len(doc['leads'])} possible references"):
            if not doc["leads"]:
                st.write("No matching text found. Inspect the original document.")
            for hit in doc["leads"]:
                st.write(f"**PDF page {hit['page']}**")
                st.text(hit["excerpt"])
    if not s["agreement"]:
        st.caption("Request the executed loan agreement and repayment schedule.")


def change_stage(s, stage):
    """Changing stages expires confirmation and any related download controls."""
    s["stage"] = stage
    s["revision"] += 1


def analysis(s):
    """Show ratios from the confirmed rows before asking for repayment assumptions."""
    r = s["record"]
    st.subheader("Financial analysis")
    st.caption(f"{r['scope']} / {r['currency']} × {r['scale']:,} / figures confirmed by reviewer")
    rows = [
        {"Indicator": label, **{str(p["year"]): review.display(key, p[key]) for p in s["periods"]}}
        for key, label in review.RATIOS.items()
    ]
    st.table(rows)
    with st.expander("Confirmed figures and source pages"):
        st.table(
            [
                {
                    "Item": review.NAMES[k],
                    str(r["years"][0]): f"{int(v['values'][0]):,}",
                    str(r["years"][1]): f"{int(v['values'][1]):,}",
                    "Page": str(v["page"]),
                    "Source": v["origin"],
                }
                for k, v in r["fields"].items()
            ]
        )
        omitted = [label for k, label in review.NAMES.items() if k not in r["fields"]]
        if omitted:
            st.caption("Unavailable / " + ", ".join(omitted))
    if any(p["balance"] != "Matched" for p in s["periods"]):
        st.warning(
            "Balance check incomplete. Verify assets, liabilities and equity before relying on these results."
        )
    else:
        st.write("Assets reconcile to liabilities plus equity in both periods.")
    st.caption(
        "A missing input or nonpositive denominator leaves the corresponding ratio withheld."
    )
    if st.button("Prioritize findings with local Qwen", disabled=not review.facts(r, None)):
        with st.spinner("Checking the proposed order…", show_time=True):
            try:
                s["summary"] = review.narrative(r, finance_view.worker())
            except (ValueError, RuntimeError, TimeoutError, OSError, ImportError):
                s["summary"] = review.narrative(r)
                st.warning("Local model unavailable. Showing the standard order.")
    st.caption(
        s["summary"]["mode"] + ". Only confirmed trend sentences are sent to the local model."
    )
    for line in s["summary"]["notes"]:
        st.write(line)
    leads(s)
    st.subheader("Repayment scenario")
    st.caption(
        "Optional annual assumptions in the same printed units. Do not substitute operating cash flow for contractual cash available for debt service."
    )
    inputs = s["inputs"]
    with st.expander(
        "Enter debt and cash assumptions", expanded=any(inputs.get(k) for k in review.ASSUMPTIONS)
    ):
        cols = st.columns(2)
        for i, (k, label) in enumerate(review.ASSUMPTIONS.items()):
            inputs[k] = (
                cols[i % 2]
                .text_input(label, inputs.get(k, ""), key="intake_assume_" + k, max_chars=27)
                .strip()
            )
        inputs["bps"] = rate_control("intake_stress", inputs["bps"])
    try:
        calc = stress({"fields": {}}, inputs)
    except ValueError as exc:
        st.error(str(exc))
        return
    if any(inputs.get(k) for k in review.ASSUMPTIONS):
        st.write(
            f"Assumed DSCR **{review.display('dscr', calc['dscr'])}** → **{review.display('dscr', calc['stressed_dscr'])}**. Additional interest **{calc['increment'] or 'Withheld'}**."
        )
    else:
        st.caption("DSCR withheld until repayment assumptions are supplied.")
    st.button("Review memo", type="primary", on_click=change_stage, args=(s, "Handoff"))


def handoff(s):
    """Preview the same financial record that will be included in both downloads."""
    st.subheader("Review memo")
    s["comment"] = st.text_area(
        "Analyst comment", s["comment"], max_chars=1500, key="intake_comment"
    )
    args = (s["source"], s["agreement"], s["record"], s["summary"], s["inputs"], s["comment"])
    # Build the text for inspection before enabling either download.
    text = review.preview(*args)
    st.text(text)
    confirmed = st.checkbox(
        "I reviewed the sources, corrections and assumptions.",
        key="intake_final_" + str(s["revision"]) + sha256(text.encode()).hexdigest(),
    )
    if confirmed:
        text, data = review.package(*args, confirmed=True)
        a, b = st.columns(2)
        a.download_button(
            "Download memo",
            text,
            "financial-review.txt",
            "text/plain",
            type="primary",
            on_click="ignore",
        )
        b.download_button(
            "Download review JSON",
            data,
            "financial-review.json",
            "application/json",
            on_click="ignore",
        )


def render():
    """Provide one independent upload draft without modifying a sample case."""
    s = st.session_state.get("intake")
    if not s:
        start()
        return
    step = {"Verify": "2 of 4", "Analysis": "3 of 4", "Handoff": "4 of 4"}[s["stage"]]
    st.html(
        f'<div class="cover"><small>Uploaded statement / {step} / {s["stage"]}</small><h2>{escape(s["draft"]["issuer"] or "Confirm reporting company")}</h2><div class="sub">{len(s["source"]["fields"])} of 8 figure pairs located / Analyst review required</div></div>'
    )
    with st.container(horizontal=True):
        if s["stage"] != "Verify":
            st.button("Edit source figures", on_click=change_stage, args=(s, "Verify"))
        if s["stage"] == "Handoff":
            st.button("Return to analysis", on_click=change_stage, args=(s, "Analysis"))
        if st.button("Clear upload"):
            s["clear"] = True
    if s.get("clear"):
        st.warning("Clear this draft, including corrections? Download your memo first.")
        if st.button("Clear documents and draft"):
            del st.session_state.intake
            st.rerun()
        if st.button("Keep draft"):
            s.pop("clear")
            st.rerun()
        return
    {"Verify": verify, "Analysis": analysis, "Handoff": handoff}[s["stage"]](s)

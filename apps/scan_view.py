"""Local scan comparison and the frozen evaluation."""

import atexit
import json
import streamlit as st
from credit_review.scan.reconcile import EQUATIONS, required, reconcile
from credit_review.service import ROOT
from credit_review.scan.amounts import parse, parts
from credit_review.scan.review import SOURCES, TASKS, evidence, review, ScanWorker


@st.cache_resource
def worker():
    """Reuse the local vision worker for disputed crops."""
    proc = ScanWorker()
    atexit.register(proc.close)
    return proc


def benchmark():
    """Show cell accuracy separately from complete paired readings."""
    st.subheader("Can OCR preserve both years on image-only pages?")
    scores = json.loads((ROOT / "reports/scan/scorecard.json").read_text())
    st.caption(
        "Three unseen public water utilities · 24 manually located rows · two year columns. Both years must match, including signs and printed dashes."
    )
    st.table(
        [
            {
                "Reader": k,
                "Exact / 24": r["pair_exact"],
                "Wrong": r["wrong_pairs"],
                "Held": 24 - r["returned"],
                "Median ms": r["p50_ms"],
            }
            for k, r in scores.items()
        ]
    )
    st.caption(
        "Qwen read all 46 amounts but invented digits for two dashes. Two matching readers held that row and a doubtful allowance. Timings exclude startup. The last two rows sum the three reader times."
    )


def display_number(value):
    """Keep unavailable cell values distinct from printed zeroes."""
    if value == "dash":
        return "Printed dash"
    whole, _, fraction = value.partition(".")
    return f"{int(whole):,}".replace(",", ".") + ("," + fraction if fraction else "")


def render():
    """Compare OCR readings and expose amounts that still need review."""
    st.subheader("Verify a scanned row")
    st.caption(
        "Check the source row and both dates before using any figure. Rows and dates were selected manually. No amount enters the credit decision."
    )
    a, b = st.columns([3, 2])
    code = a.selectbox(
        "Public report",
        list(dict.fromkeys(t["doc"] for t in TASKS.values())),
        format_func=lambda k: k + " · " + TASKS[k + "-01"]["issuer"],
    )
    key = b.selectbox(
        "Statement row",
        [i for i, t in TASKS.items() if t["doc"] == code],
        format_func=lambda k: k + " · " + TASKS[k]["label"],
        key="row_" + code,
    )
    q = TASKS[key]
    left, right = q["periods"]
    st.markdown(
        f"[Source PDF · page {q['page']}]({SOURCES[code]['url']}#page={q['page']})  ·  {left} and {right}  ·  {q['unit']}  ·  {SOURCES[code]['split']} sample"
    )
    try:
        cells, strip = evidence(key)
    except FileNotFoundError:
        st.info(
            "Restore the public scans and install the optional OCR assets described in the README."
        )
        st.code("python scripts/fetch_filings.py --scan")
        return
    st.image(strip, width="stretch")
    with st.expander("Inspect enlarged cells"):
        for col, year, cell in zip(st.columns(2), q["periods"], cells):
            col.image(cell, caption=year, width="stretch")
    full = st.toggle(
        "Compare all three readers",
        help="Always send both crops to the local vision model. This can take several seconds.",
    )
    st.caption(
        "Full comparison runs PaddleOCR, Tesseract and Qwen3-VL."
        if full
        else "Fast mode calls Qwen3-VL only when a third reading could change the outcome."
    )
    last = st.session_state.get("scan_result")
    if last and (last["task"]["id"] != key or (last["mode"] == "compare") != full):
        del st.session_state["scan_result"]
        last = None
    if st.button("Read both years", type="primary"):
        st.session_state.pop("scan_result", None)
        with st.spinner("Reading the two cells locally…"):
            last = review(key, cells, worker(), full)
            st.session_state.scan_result = last
    if not last:
        return subtotal(code)
    if last["candidate"]:
        st.success("Matching readings · confirm against the original")
        for c, year, value in zip(st.columns(2), q["periods"], last["candidate"]):
            c.metric(year + " · IDR", display_number(value))
    else:
        st.warning(
            "Pair held for manual review. Check signs, separators and printed dashes in the source. No amount proposed."
        )
    rows = last["readings"]
    st.caption(
        f"{len(rows)} readers · {last['elapsed_ms'] / 1000:.2f} s including setup · Raw transcriptions below may contain errors."
    )
    table = []
    for r in rows:
        pair = parse(r["raw"])
        raw = parts(r["raw"])
        status = (
            "Incomplete"
            if None in pair
            else "Matches"
            if list(pair) == last["candidate"]
            else "Check"
        )
        table.append(
            dict(
                zip(
                    ["Reader", left, right, "Check", "Time (ms)"],
                    [r["reader"], *[x.strip() or "Unreadable" for x in raw], status, r["ms"]],
                )
            )
        )
    st.dataframe(table, hide_index=True, width="stretch")
    st.download_button(
        "Download scan evidence",
        json.dumps(last, indent=2),
        file_name=key + ".json",
        mime="application/json",
        on_click="ignore",
    )
    subtotal(code)


def subtotal(code):
    """Display the subtotal used for the arithmetic check."""
    if code not in EQUATIONS:
        return
    keys = required(code)
    label = EQUATIONS[code][0]
    with st.expander("Check a subtotal across rows"):
        st.caption(
            f"{label} · {len(keys) - 1} signed components and one printed total. Uses fast mode for both periods. Row mapping is manual."
        )
        if st.button("Verify subtotal", key="sum_" + code):
            rows = {}
            bar = st.progress(0)
            for n, k in enumerate(keys, 1):
                bar.progress((n - 1) / len(keys), text=TASKS[k]["label"])
                rows[k] = review(k, evidence(k)[0], worker())
            bar.empty()
            answers = {k: r["candidate"] for k, r in rows.items()}
            check = reconcile(code, answers)
            if check["status"] == "held":
                st.warning(
                    "Subtotal held. Inspect "
                    + ", ".join(check["missing"])
                    + ". No missing amount was inferred."
                )
            elif check["status"] == "balanced":
                st.success(
                    "Both printed totals match the signed components. Verify the source rows before use."
                )
            else:
                st.warning(
                    "Subtotal differs. Signed components minus printed total in IDR by year — "
                    + ", ".join(check["gaps"])
                )
            left, right = TASKS[keys[0]]["periods"]
            st.dataframe(
                [
                    {
                        "Row": k + " · " + TASKS[k]["label"],
                        left: display_number(v[0]) if v else "Held",
                        right: display_number(v[1]) if v else "Held",
                    }
                    for k, v in answers.items()
                ],
                hide_index=True,
                width="stretch",
            )
            st.download_button(
                "Download subtotal evidence",
                json.dumps(dict(rows=rows, check=check), indent=2),
                file_name=code + "-subtotal.json",
                mime="application/json",
                on_click="ignore",
            )

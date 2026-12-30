"""Analyst-facing source review. All results remain provisional."""

import atexit
import hashlib
import json
from time import perf_counter
from decimal import Decimal
import streamlit as st
from credit_review.inference import ScopeWorker
from credit_review.filings.pages import _LOCK
from credit_review.hybrid.ocr import bitmap, recognize
from credit_review.scope.catalog import ROOT, SOURCES, read, roster, path_for
from credit_review.scope.anchors import inventory, snippets, check_bank
from credit_review.scope.reader import review, menu
from credit_review.scope.safety import corroborates


@st.cache_resource
def worker():
    """Reuse the local clause selection worker."""
    proc = ScopeWorker()
    atexit.register(proc.close)
    return proc


@st.cache_data(max_entries=5, show_spinner=False)
def ingest(code, stamp):
    """Read the issuer evidence for the requested scope."""
    return read(code)


def benchmark():
    """Show borrower and lender attribution results."""
    metrics = json.loads((ROOT / "reports/scope/fresh_scores.json").read_text())
    st.subheader("Does the evidence belong to the requested borrower?")
    st.caption(
        "Second issuer test · 7 new filings · 25 numeric questions and 7 missing-term controls. Labels were prepared internally. One correct page and section per question."
    )
    st.table(
        [
            {
                "Method": title,
                "Exact / 25": x["exact"],
                "Wrong section": x["wrong_scope"],
                "Withheld / 25": x["miss"],
                "Unsupported / 7": x["unsupported"],
                "Model p50 / p95": f"{x['p50']} / {x['p95']} ms" if x["calls"] else "No LLM",
            }
            for title, x in [
                (title, metrics[k])
                for title, k in [
                    ("BM25 + Qwen", "legacy"),
                    ("Scoped phrases", "rules"),
                    ("Scoped Qwen + checks", "checked"),
                ]
            ]
        ]
    )
    st.caption(
        "The checked pipeline produced 15 correct proposals out of 16. A later syndicated-loan check withheld the remaining error on replay. That change still needs a new issuer test. Only 17 requests needed Qwen inference."
    )
    st.divider()


def task_label(q):
    """Identify the borrower and requested metric in the selector."""
    return " · ".join([q["id"], q["entity"], q["bank"] or "Any lender", q["metric"]])


def open_page(code, n):
    """Display the relevant source page for manual review."""
    st.markdown(f"[{code} · PDF page {n}]({SOURCES[code]['url']}#page={n})")


def ocr_check(q, pages, native, n, path):
    """Compare native and OCR readings at the selected location."""
    code = q["doc"]
    with st.expander("Compare page image with OCR and Qwen"):
        st.caption(
            "120 dpi · Tesseract Indonesian + English → scope filter → Qwen. A scan cannot replace a missing native result."
        )
        page = st.number_input("Page to inspect", 1, len(pages), n, key="scan" + q["id"])
        key = (q["id"], page)
        if st.button("Read pixels with OCR", key="scope_ocr"):
            st.session_state.pop("scope_scan", None)
            try:
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != SOURCES[code]["sha256"]:
                    raise ValueError
                with st.spinner("Reading the page image and checking candidate phrases…"):
                    start = perf_counter()
                    with _LOCK:
                        image = bitmap(raw, page, 120)
                    text = " ".join(recognize(image, ROOT / ".local-models/ocr").split())
                    ms = round((perf_counter() - start) * 1000)
                    raster_pages = [""] * (page - 1) + [text]
                    rows = inventory(raster_pages, roster(code))
                    result = review(worker().choose, rows, raster_pages, q)
                    st.session_state.scope_scan = (key, text, image, result, ms)
            except (ImportError, OSError, ValueError, RuntimeError, TimeoutError):
                st.warning(
                    "Unable to read this page. Verify PDF, Tesseract language files and local model setup."
                )
        state = st.session_state.get("scope_scan")
        if not state or state[0] != key:
            return
        _, text, image, result, ms = state
        if corroborates(native, result["checked"]):
            st.info(
                "OCR and native text agree on page, operator and value. Check the borrower heading in the image."
            )
        else:
            st.warning("No independent confirmation. Hold the term and check the original PDF.")
        latency = f"Qwen {result['ms']:,} ms" if result["ms"] else "Qwen skipped by scope checks"
        st.caption(f"Rendered and recognized in {ms:,} ms · {latency} · {len(text):,} characters")
        a, b = st.columns(2)
        a.image(image, caption=f"{code} · physical page {page}")
        b.text_area("OCR transcript", text, disabled=True, height=380, key=f"scope_text{key}{ms}")


def render():
    """Guide the analyst through entity and facility checks."""
    st.title("Check the borrower before the ratio")
    st.caption(
        "Public filings · No credit decision. Review the actual agreement, effective period and any waiver."
    )
    a, b = st.columns([1, 2])
    code = a.selectbox("Issuer", list(SOURCES), key="scope_doc")
    tasks = roster(code)
    selected = b.selectbox(
        "Borrower, lender and metric",
        range(len(tasks)),
        index=2 if code == "ZATA" else 0,
        format_func=lambda j: task_label(tasks[j]),
        key="scope_req" + code,
    )
    q = tasks[selected]
    path = path_for(code)
    if not path.is_file():
        st.info("Local PDFs and Qwen are required. Recorded results are in AI evaluation.")
        st.code("python scripts/fetch_filings.py --scope")
        return
    stamp = path.stat().st_mtime_ns
    key = (q["id"], stamp)
    if st.session_state.get("scope_key") != key:
        st.session_state.update(scope_key=key, scope_result=None, scope_scan=None)
    if st.button("Check entity with Qwen", type="primary"):
        st.session_state.update(scope_result=None, scope_scan=None)
        try:
            with st.spinner("Checking the filing, borrower and lender before model selection…"):
                start = perf_counter()
                pages, rows = ingest(code, stamp)
                result = review(worker().choose, rows, pages, q)
                st.session_state.scope_result = (result, round(1000 * (perf_counter() - start)))
        except (OSError, ValueError, RuntimeError, TimeoutError):
            st.warning("Check the verified PDF and offline Qwen installation, then retry.")
    if not st.session_state.scope_result:
        st.info(
            "Start with ZATA D09. Compare BZM with BDM on D13, then inspect the bilingual conflict on BRPT H08."
        )
        return
    result, elapsed = st.session_state.scope_result
    pages, rows = ingest(code, stamp)
    checked = result["checked"]
    status = result["status"]
    matched = next(
        (r for r in rows if checked and (r["page"], r["pos"]) == (checked["page"], checked["pos"])),
        None,
    )
    metric_rows = [r for r in rows if r["metric"] == q["metric"]]
    scope_rows = [
        r for r in metric_rows if r["entity"] == q["entity"] and check_bank(q["bank"], r["lender"])
    ]
    timing = f"Qwen {result['ms']:,} ms" if result["ms"] else "Qwen skipped by scope checks"
    st.caption(
        f"Verified PDF · {len(pages)} pages · {len(metric_rows)} metric mentions · {len(scope_rows)} in scope · {timing} · {elapsed:,} ms total"
    )
    if matched:
        with st.container(border=True):
            st.markdown("**Provisional evidence · manual verification required**")
            a, b, c = st.columns(3)
            a.metric("Borrower", matched["entity"])
            b.metric("Lender mention", matched["lender"] or "Unspecified")
            c.metric(q["metric"], f"{matched['op']} {Decimal(matched['value']).normalize():f}×")
            open_page(code, matched["page"])
            parts = snippets(pages, matched)
            for title, text in [
                ("Borrower context", parts["subject"]),
                (f"Lender context · p. {matched['bank_page']}", parts["bank"]),
                ("Covenant", parts["clause"]),
            ]:
                if text:
                    st.caption(title)
                    st.text("… " + text.replace("\uf0b7", "•") + " …")
            if matched["bank_page"] != matched["page"]:
                open_page(code, matched["bank_page"])
            st.caption(
                "The wording may be conditional or apply only after a grace period. Inspect the full note."
            )
    else:
        explanation = {
            "no scope evidence": "No supported phrase links this metric to the requested borrower and lender.",
            "competing limits": "Conflicting directions or limits. Inspect both language versions and the binding agreement.",
            "model disagreement": "Qwen did not confirm the selected metric and limit.",
            "too many candidates": "Narrow the facility before interpreting a limit.",
            "facility uncertain": "A syndicated facility may share this lender. Confirm the exact agreement.",
        }
        st.warning("Review on hold · " + explanation[status])
    with st.expander("Compare similar clauses across the filing", expanded=not bool(matched)):
        seen = set()
        for r in metric_rows:
            identity = (r["page"], r["entity"], r["lender"], r["op"], Decimal(r["value"]))
            if identity in seen:
                continue
            seen.add(identity)
            st.text(
                f"p. {r['page']} · {r['entity'] or 'Unresolved'} · {r['lender'] or 'Unspecified'} · {r['phrase']}"
            )
        if not metric_rows:
            st.caption("No matching phrase in native PDF text.")
        st.caption(
            "These are automatically inferred labels. Other facilities can share identical terms."
        )
    with st.expander("How Qwen made its selection"):
        st.caption(
            "The parser identifies candidate entities and limits. Qwen sees only scoped phrases and their metric codes. The checker validates the selection."
        )
        if result["ms"]:
            for i, r in enumerate(menu(rows, q), 1):
                st.text(f"{i}. {r['metric']} | {r['phrase']}")
            st.code("Qwen output  " + result["raw"], language=None)
        else:
            st.text("No Qwen call was required.")
    page = matched["page"] if matched else (scope_rows or metric_rows or [dict(page=1)])[0]["page"]
    ocr_check(q, pages, checked, page, path)

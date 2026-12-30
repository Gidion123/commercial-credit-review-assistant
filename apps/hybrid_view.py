"""Local retrieval workbench. Keep proposed evidence separate from credit decisions."""

import atexit
import hashlib
import json
import re
import time
from decimal import Decimal

import streamlit as st
from credit_review.service import ROOT
from credit_review.filings.pages import _LOCK
from credit_review.hybrid.pages import read_all, windows, excerpt
from credit_review.hybrid.ocr import bitmap, recognize
from credit_review.hybrid.pick import candidates, alternatives
from credit_review.inference import HybridWorker

DATA = ROOT / "data/hybrid"
SOURCES = json.loads((DATA / "sources.json").read_text())
TASKS = json.loads((DATA / "queries.json").read_text())
ASSETS = ROOT / ".local-models/ocr"


@st.cache_resource
def worker():
    """Reuse the search worker between queries."""
    proc = HybridWorker()
    atexit.register(proc.close)
    return proc


@st.cache_data(max_entries=6, show_spinner=False)
def document(code, stamp):
    """Load the selected document for passage retrieval."""
    path = ROOT / ".local-pdfs/hybrid" / (code + ".pdf")
    with _LOCK:
        pages = read_all(path, SOURCES[code])
    return pages, windows(pages)


def benchmark():
    """Compare recorded sparse, dense and reranked searches."""
    test = json.loads((ROOT / "reports/hybrid/scorecard.json").read_text())["test"]
    st.subheader("Can we find the right page and read the right term?")
    st.caption(
        "New filings · 3 test issuers · 16 page targets, including 2 waiver questions · 3 missing-term controls. Internal reference labels, pending independent review."
    )
    st.table(
        [
            {
                "Search": method,
                "Top 1": f"{s['top1']} / {s['n']}",
                "Top 3": f"{s['hit3']} / {s['n']}",
                "MRR@10": s["mrr10"],
                "nDCG@5": s["ndcg5"],
            }
            for method, s in test["retrieval"].items()
        ]
    )
    st.markdown(
        "**Joint match** requires the reference page, operator and normalized limit. Both readers received identical BM25 excerpts."
    )
    st.table(
        [
            {
                "Direct reader": name,
                "Valid format": f"{x['valid']} / {x['n']}",
                "Joint match": f"{x['joint']} / {x['targets']}",
                "Abstained on missing": f"{x['abstained']} / {x['controls']}",
                "p50 / p95 (ms)": f"{x['p50']} / {x['p95']}",
            }
            for name, x in test["readers"].items()
        ]
    )
    st.write(
        "After inspecting the errors, we asked the models to choose a phrase. On the same 14 targets, Qwen matched 10, SmolLM2 matched 6 and direct phrase matching found 11. All three returned some wrong pages. This follow-up needs a fresh test set."
    )
    st.caption(
        "OCR matched 12 of 12 short reference snippets at 120 dpi. This measures selected text on rendered pages only."
    )
    st.divider()


def ocr_panel(code, path, pages, default):
    """Display OCR text beside the source page for manual checking."""
    with st.expander("Page image and lightweight OCR"):
        n = st.number_input(
            "Physical PDF page", 1, len(pages), default, key=f"ocrpage{code}{default}"
        )
        st.caption(
            f"PDF text layer · {len(pages[n - 1]):,} characters. Tesseract uses Indonesian and English at 120 dpi. OCR stays outside the search index."
        )
        ident = (code, n)
        left, right = st.columns(2)
        show = left.button("Show page image", width="stretch")
        read = right.button("Run lightweight OCR", width="stretch")
        if show or read:
            try:
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != SOURCES[code]["sha256"]:
                    raise ValueError
                with _LOCK:
                    image = bitmap(raw, n, 120)
                with st.spinner("Reading pixels locally…"):
                    start = time.perf_counter()
                    text = recognize(image, ASSETS) if read else None
                    st.session_state.raster = (
                        ident,
                        image,
                        text,
                        round((time.perf_counter() - start) * 1000),
                    )
            except (ImportError, OSError, RuntimeError, ValueError):
                st.warning(
                    "Check the filing revision and install the optional OCR package and language files."
                )
                return
        result = st.session_state.get("raster")
        if result and result[0] == ident:
            _, image, text, ms = result
            left.image(image, caption=f"{code} · page {n}")
            if text is not None:
                right.markdown(f"**OCR transcript · {ms:,} ms**")
                right.caption("Check digits and direction against the image before using the text.")
                right.text_area(
                    "Recognized text", text, height=420, disabled=True, key=f"ocr{ident}{ms}"
                )
            else:
                right.text(pages[n - 1][:1200] or "No embedded text. Try OCR.")


def reader(q, hit, context):
    """Inspect a candidate phrase from the retrieved context."""
    if q["metric"] == "WAIVER":
        st.info(
            "Read the waiver terms, addressee and dates in the source. No numeric reader applies."
        )
        return
    mode = st.radio("Reader task", ["Choose a phrase", "Generate JSON"], horizontal=True)
    action = "pick" if mode == "Choose a phrase" else "read"
    if action == "pick":
        phrases = candidates(context)
        if not phrases:
            st.info("No supported numeric phrase in this passage. Inspect another page.")
            return
        with st.expander(f"Inspect {len(phrases)} source phrases"):
            for j, r in enumerate(phrases, 1):
                st.text(f"{j}. {r['phrase']}")
        st.caption(
            "The model chooses a phrase by metric. Code converts units and checks the selected label. Verify the facility yourself."
        )
    else:
        st.caption(
            "Direct generation can reverse minimum and maximum. Compare the raw output with the passage."
        )
    for col, name in zip(st.columns(2), ["Qwen", "SmolLM2"]):
        with col:
            key = (q["id"], hit["index"], action, name)
            if st.button("Read with " + name, width="stretch"):
                with st.spinner("Running " + name + " on CPU…"):
                    try:
                        result = worker().extract(
                            dict(id=q["id"], name=name, hit=hit), "", action, timeout=110
                        )
                        st.session_state.outputs[key] = result
                    except (RuntimeError, TimeoutError, OSError, ValueError):
                        st.warning("Run the search again and verify the reader weights.")
            result = st.session_state.outputs.get(key)
            if result:
                st.markdown(f"**{name} · {result['status']}**")
                st.caption(f"{result['ms']:,} ms inference · {result['total_ms']:,} ms round trip")
                item = result.get("item")
                if item:
                    st.text(item["phrase"])
                    st.code(
                        f"{q['metric']} {item['op']} {Decimal(item['value']):f}×", language=None
                    )
                elif result["status"] != "phrase match":
                    st.caption("No usable term. Review the source.")
                st.code("Raw output  " + result["response"], language=None, wrap_lines=True)


def render():
    """Run the selected search strategy and display ranked evidence."""
    st.title("Find a covenant across a filing")
    st.caption(
        "Find likely pages by phrase or meaning. Use Entity check to verify who owes the obligation."
    )
    a, b = st.columns(2)
    code = a.selectbox(
        "Public filing", list(SOURCES), format_func=lambda x: x + " · " + SOURCES[x]["issuer"]
    )
    meta = SOURCES[code]
    tasks = {x["id"]: x for x in TASKS if x["doc"] == code}
    q = tasks[
        b.selectbox(
            "Scope and metric",
            list(tasks),
            format_func=lambda i: f"{i} · {tasks[i]['scope']} · {tasks[i]['metric']}",
            key="tasks" + code,
        )
    ]
    path = ROOT / ".local-pdfs/hybrid" / (code + ".pdf")
    if not path.exists():
        st.info(
            "The live comparison needs verified local PDFs and model weights. See AI evaluation for recorded results."
        )
        st.code(
            "python scripts/fetch_filings.py --hybrid\npython scripts/setup_models.py --only search"
        )
        return
    try:
        pages, rows = document(code, path.stat().st_mtime_ns)
    except (OSError, ValueError):
        st.error("Filing revision mismatch. Search paused.")
        return
    query = st.text_input(
        "Search wording · editing this only changes retrieval",
        q["query"],
        max_chars=220,
        key="query" + q["id"],
    ).strip()
    identity = (q["id"], query)
    if st.session_state.get("search_key") != identity:
        st.session_state.update(search_key=identity, ranking=None, outputs={})
    a, b = st.columns([1, 2])
    if a.button(
        "Compare retrieval",
        type="primary",
        width="stretch",
        disabled=not re.search(r"[^\W_]", query),
    ):
        st.session_state.update(ranking=None, outputs={})
        with st.spinner("Searching locally. First use may build the index…"):
            try:
                st.session_state.ranking = worker().extract(
                    dict(id=q["id"], query=query), "", "search", timeout=150
                )
            except (OSError, RuntimeError, ValueError, TimeoutError):
                st.warning(
                    "Search unavailable. Verify the search assets with python scripts/setup_models.py --only search --check."
                )
    b.caption(
        f"{meta['date']}  ·  {len(pages)} pages  ·  {len(rows):,} passages  ·  SHA-256 verified"
    )
    result = st.session_state.ranking
    if not result:
        thin = [i for i, t in enumerate(pages, 1) if len(t) < 100]
        st.info(
            f"Pages with little embedded text · {len(thin)}. Inspect a page below if a clause is missing."
        )
        ocr_panel(code, path, pages, thin[0] if thin else 1)
        return
    ranks = result["ranks"]
    t = result["timings"]
    st.caption(
        f"BM25 {t['bm25']:.1f} ms  ·  Dense + fusion {t['dense']:.1f} ms  ·  Rerank + blend {t['rerank']:.1f} ms  ·  Worker round trip {result['total_ms']:,} ms"
    )
    for col, (method, hits) in zip(st.columns(5), ranks.items()):
        col.markdown(f"**{method}**")
        col.caption(" → ".join("p. " + str(x["page"]) for x in hits[:3]))
    a, b = st.columns(2)
    method = a.selectbox("Ranking method", list(ranks))
    top = ranks[method][:3]
    rank = b.selectbox(
        "Evidence page",
        [0, 1, 2],
        format_func=lambda x: f"Rank {x + 1} · page {top[x]['page']}",
        key=f"page{q['id']}{method}{query}",
    )
    hit = top[rank]
    n = hit["page"]
    context = excerpt(pages, rows[hit["index"]])
    terms = alternatives(pages, rows, top, q["metric"])
    if len({(d, v) for _, d, v in terms}) > 1:
        st.warning(
            "Different limits found across the top three pages. Compare the entities and facilities before using a number."
        )
    elif len({p for p, _, _ in terms}) > 1:
        st.info(
            "The same limit appears on multiple pages. Confirm which agreement applies even when the numbers agree."
        )
    if len(terms) > 1:
        for (page, _, _), phrase in terms.items():
            st.markdown(f"[Page {page}]({meta['url']}#page={page}) · {phrase}")
    with st.container(border=True):
        st.markdown(
            f"**{code} · {q['scope']} · {q['metric']}**  /  [Open original PDF at page {n}]({meta['url']}#page={n})"
        )
        st.text(context.replace("\uf0b7", "•"))
        st.caption("Unverified passage · repeated wording can belong to a different borrower.")
        reader(q, hit, context)
    ocr_panel(code, path, pages, n)

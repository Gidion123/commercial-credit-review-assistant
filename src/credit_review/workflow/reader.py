"""A single immutable filing feeds both readers. Never join on issuer name alone."""

from hashlib import sha256
import json
from .sections import supplement
from .coverage import coverage
from time import perf_counter
import re
from ..service import ROOT
from ..auto.review import proof
from ..credit_analysis import review as finance
from ..debt import review as debt
from ..filings.pages import _LOCK
from ..hybrid.pages import read_all, windows
from ..hybrid.pick import candidates
from ..hybrid.ranking import Lexical, page_order
from ..inference import LocalModel

STUDY = json.loads((ROOT / "data/reliability/sources.json").read_text())
PUBLIC = {**finance.SOURCES, **debt.SOURCES, **STUDY}
QUERY = "covenant financial ratios rasio keuangan wajib mempertahankan debt service coverage debt to equity minimum maximum"


class PassageWorker(LocalModel):
    """Run the optional passage scorer in a separate process."""

    worker_module = "lab.workflow_worker"


def path(code):
    """Locate the registered PDF under its collection directory."""
    return ROOT / ".local-pdfs" / PUBLIC[code]["folder"] / (code + ".pdf")


def content(code):
    """Read only the exact PDF revision recorded in the source register."""
    raw = path(code).read_bytes()
    if sha256(raw).hexdigest() != PUBLIC[code]["sha256"]:
        raise ValueError("Revision mismatch")
    return raw


def align(a, z):
    """Reject conflicting periods, scales or amounts shared by both readers."""
    basis = a.get("basis")
    if basis and (basis["currency"] != "IDR" or basis["years"] != [2025, 2024]):
        raise ValueError("Unsupported reporting basis")
    if z.get("scale") and (
        z.get("year") != 2025
        or z.get("currency") != "IDR"
        or (basis and basis["scale"] != z["scale"])
    ):
        raise ValueError("Mixed reporting basis")
    for k in a["fields"].keys() & z["fields"].keys():
        x, y = a["fields"][k], z["fields"][k]
        if x["page"] != y["page"] or int(x["values"][0]) != y["value"]:
            raise ValueError("Conflicting " + k + " evidence")
    return (basis or z).get("scale")


def read(code):
    """Use one verified filing for both the statement and debt reviews."""
    start = perf_counter()
    raw = content(code)
    meta = PUBLIC[code]
    digest = meta["sha256"]
    search = finance.discover(raw, digest)
    a = finance.extract(search, finance.tables(raw, search))
    notes = debt.candidates(raw)
    z = debt.decode(raw, digest, notes["notes"])
    z = supplement(raw, digest, z)
    scale = align(a, z)
    details = debt.enrich(raw, z, notes)
    matched = debt.bridge(raw, z, details)
    summary = debt.overview(z)
    summary["bank_basis"] = "statement rows"
    if matched:
        summary.update(bank=matched["bank"], bank_basis="reconciled maturity note")
    f = dict(
        code=code,
        source=meta,
        search=search,
        result=a,
        checks=finance.assessment(a),
        review_only=True,
    )
    d = dict(
        code=code,
        source=meta,
        report=z,
        details=details,
        bridge=matched,
        summary=summary,
        notes=notes,
        review_only=True,
    )
    d["coverage"] = coverage(d)
    return dict(
        code=code,
        source=meta,
        scale=scale,
        finance=f,
        debt=d,
        ms=round(1000 * (perf_counter() - start)),
    )


def evidence(case):
    """Collect the source references available for inspection."""
    a = case["finance"]["result"]
    d = case["debt"]
    rows = {}
    for key, r in a["fields"].items():
        rows["F." + key] = dict(
            r, value=int(r["values"][0]), anchors=a["headers"][str(r["page"])]["anchors"]
        )
    for key, r in {
        **d["report"]["fields"],
        **d["details"],
        **(d["bridge"] or {}).get("evidence", {}),
    }.items():
        rows["D." + key] = r
    return rows


def preview(case, key):
    """Render the requested evidence from the registered document."""
    r = evidence(case)[key]
    n = r["page"]
    data = dict(fields={key: r}, headers={str(n): dict(year_boxes=r["anchors"])})
    return proof(
        content(case["code"]),
        dict(result=data, source=case["source"], ranking=[dict(page=n, source="native")]),
        key,
    )


def passages(code, worker=None):
    """Retrieve candidate passages without treating them as binding terms."""
    start = perf_counter()
    with _LOCK:
        pages = read_all(path(code), PUBLIC[code])
    # Keep only windows with a plausible obligation or ratio reference.
    rows = [
        r
        for r in windows(pages)
        if re.search(
            r"covenant|rasio keuangan|financial ratios?|debt service coverage|debt to equity|\bdscr\b|interest coverage|rasio lancar",
            r["text"],
            re.I,
        )
    ]
    mode = "BM25"
    hits = []
    if rows:
        lex = Lexical(rows)
        scores = lex.score(QUERY)
        order, by_page = page_order(rows, scores)
        ids = [by_page[n] for n in order[:5] if scores[by_page[n]] > 0]
        if worker:
            answer = worker.extract(rows, QUERY, "search", timeout=120)
            ids = answer["indices"]
            mode = "BM25 + MiniLM + cross-encoder"
        for j in ids:
            r = rows[j]
            hits.append(dict(page=r["page"], text=r["text"], phrases=candidates(r["text"])))
    return dict(
        code=code,
        sha256=PUBLIC[code]["sha256"],
        mode=mode,
        hits=hits,
        windows=len(rows),
        ms=round(1000 * (perf_counter() - start)),
        binding=False,
    )

"""Coordinate the statement parser, disclosure search and evidence previews."""

import json
from time import perf_counter
from hashlib import sha256
from ..service import ROOT
from ..auto.review import proof
from ..inference import LocalModel
from .search import candidates, rank, QUERY
from .capacity import overview
from .decode import decode
from .details import enrich
from .scan import scan
from .bridge import bridge

SOURCES = {
    k: v
    for file in ("sources", "extra")
    for k, v in json.loads((ROOT / "data/debt" / (file + ".json")).read_text()).items()
}


class DebtWorker(LocalModel):
    """Run an optional comparison of debt disclosure candidates."""

    worker_module = "lab.debt_worker"


def content(code):
    """Verify the selected public filing before extraction."""
    meta = SOURCES[code]
    b = (ROOT / ".local-pdfs/debt" / (code + ".pdf")).read_bytes()
    if sha256(b).hexdigest() != meta["sha256"]:
        raise ValueError("Unexpected revision")
    return b


def review(code):
    """Build the statement, note and repayment evidence for one issuer."""
    t = perf_counter()
    b = content(code)
    meta = SOURCES[code]
    notes = candidates(b)
    report = decode(b, meta["sha256"], notes["notes"])
    extra = enrich(b, report, notes)
    matched = bridge(b, report, extra)
    totals = overview(report)
    totals["bank_basis"] = "statement rows"
    if matched:
        totals.update(bank=matched["bank"], bank_basis="reconciled maturity note")
    return dict(
        bridge=matched,
        code=code,
        source=meta,
        report=report,
        details=extra,
        summary=totals,
        notes=notes,
        review_only=True,
        ms=round(1000 * (perf_counter() - t)),
    )


def comparison(data, worker):
    """Compare ranked disclosure candidates using the optional model."""
    notes = data["notes"]["notes"]
    if not notes:
        return None
    result = worker.extract([n["excerpt"] for n in notes], QUERY, "debt", timeout=90)
    return dict(
        pages=rank(notes, result["scores"]), model_ms=result["ms"], elapsed_ms=result["total_ms"]
    )


def preview(data, key):
    """Open the page supporting a particular debt figure."""
    row = {
        **data["report"]["fields"],
        **data["details"],
        **(data["bridge"] or {}).get("evidence", {}),
    }[key]
    n = row["page"]
    result = dict(fields={key: row}, headers={str(n): dict(year_boxes=row["anchors"])})
    return proof(
        content(data["code"]),
        dict(result=result, source=data["source"], ranking=[dict(page=n, source="native")]),
        key,
    )


def scan_page(code, page):
    """Read one scanned page for manual inspection."""
    if not 1 <= page <= SOURCES[code]["pages"]:
        raise ValueError("Page out of range")
    return scan(content(code), page, ROOT / ".local-models/ocr", 260)

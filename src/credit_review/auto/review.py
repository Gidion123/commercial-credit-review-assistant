"""Run the locked pipeline without supplying page numbers, dates or reference values."""

from hashlib import sha256
import json
from time import perf_counter
from PIL import ImageDraw
import pypdfium2 as pdf
from ..inference import LocalModel
from ..filings.pages import _LOCK
from ..service import ROOT
from .pages import inventory, boxes
from .search import shortlist, query, choose
from .decode import assemble

SOURCES = {
    k: v
    for name in ("sources", "extra")
    for k, v in json.loads((ROOT / "data/auto" / (name + ".json")).read_text()).items()
}
OCR = ROOT / ".local-models/ocr"


class StatementWorker(LocalModel):
    """Isolate the optional page classifier from the statement reader."""

    worker_module = "lab.statement_worker"


def content(code):
    """Read the registered filing after checking its revision."""
    source = SOURCES[code]
    raw = (ROOT / ".local-pdfs/auto" / (code + ".pdf")).read_bytes()
    if sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("Unexpected source file")
    return raw


def analyze(code, raw, worker):
    """Find the relevant statement pages before decoding their figures."""
    start = perf_counter()
    source = SOURCES[code]
    pages = inventory(raw, source["sha256"], OCR)
    candidates = shortlist(pages)
    ms = round(1000 * (perf_counter() - start))
    use_model = worker is not None and bool(candidates)
    prediction = (
        worker.extract([query(p) for p in candidates], None, "pages", timeout=110)
        if use_model
        else dict(margins=[0.0] * len(candidates), ms=0)
    )
    ranks = choose(pages, prediction["margins"])
    selected = ranks["hybrid"]
    origins = {p["page"]: p["source"] for p in candidates}
    rows = {n: boxes(raw, n, OCR, origins[n]) for n in selected}
    result = assemble(rows)
    return dict(
        code=code,
        source=source,
        pages=len(pages),
        selected=selected,
        ranking=ranks["ranking"],
        method="MiniLM + layout" if use_model else "Layout only",
        inventory_ms=ms,
        semantic_ms=prediction["ms"],
        cold=prediction.get("cold"),
        elapsed_ms=round(1000 * (perf_counter() - start)),
        result=result,
        review_only=True,
    )


def proof(raw, review, key):
    """Render context in the visible crop box, including PDFs with a non-zero origin."""
    if sha256(raw).hexdigest() != review["source"]["sha256"]:
        raise ValueError("Different document")
    result = review["result"]
    evidence = result["fields"][key] if key != "bridge" else result["bridge"]
    n = evidence["page"]
    native = next(r["source"] for r in review["ranking"] if r["page"] == n) == "native"
    with _LOCK, pdf.PdfDocument(raw) as doc:
        p = doc[n - 1]
        x0, y0, _, _ = p.get_bbox()
        w, h = p.get_size()
        im = p.render(scale=2050 / h).to_pil().convert("RGB")
        p.close()
    dx, dy = (-x0 / w, y0 / h) if native else (0, 0)
    draw = ImageDraw.Draw(im)

    def strip(boxes, above, below):
        """Select boxes inside a vertical range for the evidence preview."""
        coords = []
        for x, y, r, b in boxes:
            bound = (
                round((x / 1000 + dx) * im.width),
                round((y / 1000 + dy) * im.height),
                round((r / 1000 + dx) * im.width),
                round((b / 1000 + dy) * im.height),
            )
            left, t, right, bottom = bound
            draw.rectangle((left - 4, t - 4, right + 4, bottom + 4), outline="#00816b", width=3)
            coords.append(bound)
        return im.crop(
            (
                0,
                max(0, min(c[1] for c in coords) - above),
                im.width,
                min(im.height, max(c[3] for c in coords) + below),
            )
        )

    header = strip(result["headers"][str(n)]["year_boxes"], 86, 38)
    row = strip(evidence["boxes"], 66, 54)
    return header, row

"""Run image-only recognition on registered public cells. Never load reference amounts."""

import json
from io import BytesIO
from base64 import b64encode
from time import perf_counter
from PIL import ImageDraw

from ..filings.pages import _LOCK
from ..inference import LocalModel
from ..service import ROOT
from .amounts import agree, parse
from .ocr import recognize
from .raster import crop, panel, prepare, render
from .routing import route

DATA = ROOT / "data/scan"
SOURCES = json.loads((DATA / "sources.json").read_text())
TASKS = {
    q["id"]: q
    for split in ["blind", "dev"]
    for q in json.loads((DATA / (split + ".json")).read_text())
}
MODES = {"PaddleOCR": ["plain"], "Tesseract": ["trim"]}


def evidence(key):
    """Collect the evidence for a registered scan task."""
    q = TASKS[key]
    code = q["doc"]
    with _LOCK:
        im, meta = render(ROOT / ".local-pdfs/scan" / (code + ".pdf"), SOURCES[code], q["page"])
    if meta["chars"] or meta["coverage"] <= 0:
        raise ValueError("Expected a scan")
    cells = [crop(im, box) for box in q["boxes"]]
    top = min(r[1] for r in q["boxes"]) * 2 - 88
    bottom = max(r[3] for r in q["boxes"]) * 2 + 88
    strip = im.crop((0, top, im.width, bottom)).convert("RGB")
    draw = ImageDraw.Draw(strip)
    for x, t, r, b in q["boxes"]:
        draw.rectangle(
            (2 * x - 3, 2 * t - top - 3, 2 * r + 3, 2 * b - top + 3), outline="#00766a", width=3
        )
    return cells, strip


class ScanWorker(LocalModel):
    """Run vision inference outside the application process."""

    worker_module = "lab.scan_worker"

    def read(self, key, cells):
        """Send the crop pair to Qwen and check the returned task identifier."""
        buf = BytesIO()
        panel(cells).save(buf, format="PNG")
        row = self.extract(key, b64encode(buf.getvalue()).decode("ascii"), "scan", timeout=120)
        if row["id"] != key or row["reader"] != "Qwen3-VL":
            raise ValueError("Mismatched evidence")
        return row


def decide(rows):
    """Require agreement on both periods from readers of the same crop pair."""
    if len({r["id"] for r in rows}) != 1:
        raise ValueError("Mixed rows")
    how = route(rows[:2])
    if len(rows) == 3:
        if rows[-1]["reader"] != "Qwen3-VL":
            raise ValueError("Unexpected reader")
        pair = agree(rows, 2)
    elif len(rows) == 2:
        pair = parse(rows[0]["raw"]) if how == "match" else (None, None)
    else:
        raise ValueError("Unexpected reader count")
    return list(pair) if None not in pair else None


def review(key, cells, worker, full=False):
    """Combine crop readings and flag unsupported amounts for manual checking."""
    q = TASKS[key]
    t = perf_counter()
    rows = list(recognize(ROOT, [(key, cells)], prepare, MODES))
    how = route(rows)
    if full or how == "vision":
        rows.append(worker.read(key, cells))
    values = decide(rows)
    return dict(
        task=q,
        source=SOURCES[q["doc"]],
        mode="compare" if full else "adaptive",
        route=how,
        readings=rows,
        candidate=values,
        status="manual_check" if values else "held",
        policy="Two complete matching pairs required. Analyst review only. Dash is not zero.",
        elapsed_ms=round(1000 * (perf_counter() - t)),
    )

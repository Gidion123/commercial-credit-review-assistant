"""Read only approved snapshots and unlabelled requests when serving an analyst."""

from hashlib import sha256
import json
from PIL import ImageDraw
from ..filings.pages import _LOCK
from ..service import ROOT
from ..hybrid.ocr import bitmap
import pypdfium2 as pdf
from .lines import lines
from .tables import bands, grid
from .structured import extract, choices_for

DATA = ROOT / "data/layout"
SOURCES = {
    k: v
    for name in ("sources", "extra")
    for k, v in json.loads((DATA / f"{name}.json").read_text()).items()
}
TASKS = {
    q["id"]: q
    for name in ("dev", "held", "transfer")
    for q in json.loads((DATA / f"{name}.json").read_text())
}
TABLES = {"JSMR": [117, 118], "LPKR": [99, 100, 103, 104]}


def path_for(code):
    """Resolve the filing location from the registered issuer code."""
    return ROOT / ".local-pdfs" / SOURCES[code]["folder"] / (code + ".pdf")


def verified(code):
    """Check the source digest before extracting page geometry."""
    content = path_for(code).read_bytes()
    if sha256(content).hexdigest() != SOURCES[code]["sha256"]:
        raise ValueError("Unexpected source revision")
    return content


def candidates(code):
    """Load the issuer’s candidate disclosures without reading gold labels."""
    tasks = [q for q in TASKS.values() if q["doc"] == code]
    with _LOCK:
        index = extract(path_for(code), SOURCES[code], tasks)
    return {q["id"]: choices_for(index, q) for q in tasks}


def inspect_table(content, n):
    """Inspect the positioned text of one table page."""
    with _LOCK, pdf.PdfDocument(content) as doc:
        page = doc[n - 1]
        cells = lines(page)
        page.close()
    return grid(cells), bands(cells)


def highlight(content, n, regions):
    """Draw original bounds in normalized top-left space. Leave context around the source."""
    with _LOCK:
        image = bitmap(content, n, 160)
    w, h = image.size
    draw = ImageDraw.Draw(image)
    scaled = []
    for region in regions:
        a, b, c, d = [round(p * side / 1000) for p, side in zip(region, [w, h, w, h])]
        draw.rectangle((a - 3, b - 3, c + 3, d + 3), outline="#007871", width=3)
        scaled.append((a, b, c, d))
    a = min(x[0] for x in scaled)
    c = max(x[2] for x in scaled)
    pad = max(35, (w * 0.47 - (c - a)) // 2)
    return image.crop(
        (
            max(0, int(a - pad)),
            max(0, min(x[1] for x in scaled) - 64),
            min(w, int(c + pad)),
            min(h, max(x[3] for x in scaled) + 64),
        )
    )

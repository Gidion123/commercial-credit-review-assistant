"""Read and annotate the exact snapshot. PDFium calls cannot overlap across sessions."""

import threading
from functools import lru_cache
import json
from ..service import ROOT
from .clauses import scan
import hashlib
import re
import pypdfium2 as pdf
from io import BytesIO
from PIL import ImageDraw

CATALOG = json.loads((ROOT / "data/filings/manifest.json").read_text())
DIRECTORY = ROOT / ".local-pdfs"
_LOCK = threading.Lock()


def snapshot(code):
    """Verify the registered PDF before opening it."""
    meta = CATALOG[code]
    data = (DIRECTORY / (code + ".pdf")).read_bytes()
    if hashlib.sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError("Unreviewed PDF revision")
    return data


def clean(text):
    """Normalize extracted whitespace for clause matching."""
    return " ".join(text.split())


def _read(content, meta):
    """Read the PDF text while respecting the shared PDFium lock."""
    pages = []
    with pdf.PdfDocument(content) as doc:
        for n, page in enumerate(doc, 1):
            tp = page.get_textpage()
            full = clean(tp.get_text_bounded())
            left = (
                clean(tp.get_text_bounded(right=page.get_width() * meta["divider"]))
                if meta["layout"] == "parallel"
                else full
            )
            pages.append(dict(page=n, full=full, source=left))
            tp.close()
            page.close()
    return pages


@lru_cache(maxsize=6)
def _index(code, content):
    """Build the searchable page index for this revision."""
    meta = CATALOG[code]
    with _LOCK:
        pages = _read(content, meta)
    # Resona is a boundary marker and is outside the reviewed lender set.
    terms = tuple(f for f in scan(pages, meta["layout"]) if f.bank != "Resona")
    return len(pages), terms


def inspect_filing(code):
    """Collect evidence for the requested public filing."""
    return _index(code, snapshot(code))


def preview(code, finding, full=False):
    """Show the source page for visual verification."""
    data = snapshot(code)
    _, peers = _index(code, data)
    if finding not in peers:
        raise ValueError("Finding absent from snapshot")
    with _LOCK:
        return render_view(data, finding, peers, full)


def locate(tp, finding, peers):
    """Resolve repeated terms by section order, or suppress the highlight."""
    page_text = tp.get_text_range()
    pattern = re.escape(finding.phrase).replace(r"\ ", r"\s+")
    spans = list(re.finditer(pattern, page_text))
    same = [f for f in peers if f.page == finding.page and f.phrase == finding.phrase]
    if len(spans) != len(same) or same.count(finding) != 1:
        return []
    span = spans[same.index(finding)]
    convert = pdf.raw.FPDFText_GetCharIndexFromTextIndex
    start = convert(tp, span.start())
    end = convert(tp, span.end() - 1)
    if start < 0 or end < start:
        return []
    if clean(tp.get_text_range(start, end - start + 1)) != finding.phrase:
        return []
    return [tp.get_rect(j) for j in range(tp.count_rects(start, end - start + 1))]


def render_view(content, finding, peers, full=False):
    """Render the selected area with the supporting text highlighted."""
    with pdf.PdfDocument(content) as doc:
        page = doc[finding.page - 1]
        tp = page.get_textpage()
        rects = locate(tp, finding, peers)
        scale = 2.4
        height = page.get_height()
        image = page.render(scale=scale).to_pil().convert("RGB")
        tp.close()
        page.close()
    pen = ImageDraw.Draw(image, "RGBA")
    top = []
    for x, y, r, t in rects:
        a, b = (height - t) * scale, (height - y) * scale
        top.extend([a, b])
        pen.rectangle(
            (x * scale - 2, a - 3, r * scale + 2, b + 3),
            fill=(255, 198, 0, 85),
            outline=(197, 125, 0, 165),
            width=1,
        )
    if top and not full:
        image = image.crop(
            (0, max(0, int(min(top)) - 145), image.width, min(image.height, int(max(top)) + 145))
        )
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue(), len(rects)

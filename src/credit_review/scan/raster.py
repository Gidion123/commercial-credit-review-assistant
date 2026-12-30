"""Visual verification inside analyst-selected regions. Coordinates use a 2240-unit long edge."""

from PIL import Image, ImageOps
import numpy as np
import pypdfium2 as pdf
import hashlib


def render(path, meta, n, edge=4480):
    """Render a registered filing page at a controlled image size."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise ValueError("PDF revision changed")
    with pdf.PdfDocument(raw) as doc:
        page = doc[n - 1]
        tp = page.get_textpage()
        chars = tp.count_chars()
        tp.close()
        w, h = page.get_size()
        coverage = max(
            (
                (x2 - x1) * (y2 - y1) / (w * h)
                for x1, y1, x2, y2 in (
                    obj.get_bounds() for obj in page.get_objects() if obj.type == 3
                )
            ),
            default=0,
        )
        im = page.render(scale=edge / max(w, h)).to_pil().convert("L")
        page.close()
    return im, dict(chars=chars, coverage=round(coverage, 4), width=im.width, height=im.height)


def crop(im, rect):
    """Extract the specified cell rectangle from a page."""
    xy = [round(v * max(im.size) / 2240) for v in rect]
    if not (0 <= xy[0] < xy[2] <= im.width and 0 <= xy[1] < xy[3] <= im.height):
        raise ValueError("Cell outside page")
    return im.crop(xy)


def prepare(cell, mode):
    """Apply the selected preprocessing variant to an isolated cell."""
    if mode == "plain":
        return cell
    a = np.asarray(cell).copy()
    a[(a < 160).mean(axis=1) > 0.63] = 255
    a[:, (a < 160).mean(axis=0) > 0.87] = 255
    ink = np.where(a < 172)
    if not len(ink[0]):
        return cell
    # Crop whitespace, keeping parentheses and separated signs on the same line.
    t, b = ink[0].min(), ink[0].max() + 1
    left, r = ink[1].min(), ink[1].max() + 1
    if r - left < 8 or b - t < 9:
        return cell
    pad = max(3, round((b - t) * 0.18))
    return ImageOps.expand(Image.fromarray(a[t:b, left:r]), pad, fill=255)


def panel(cells):
    # Preserve the printed order. Use equal-size rows and separate cells with whitespace.
    """Arrange the crops for inspection in reading order."""
    thumb = [c.resize((round(c.width * 48 / c.height), 48)) for c in cells]
    canvas = Image.new("RGB", (sum(t.width for t in thumb) + 44, 64), "white")
    off = 8
    for t in thumb:
        canvas.paste(t, (off, 8))
        off += t.width + 28
    return canvas

"""Route disputed OCR readings to a second check."""

from .amounts import parse


def route(rows):
    """Choose a review path from the available cell readings."""
    if {r["reader"] for r in rows} != {"Tesseract", "PaddleOCR"} or len(rows) != 2:
        raise ValueError("Two OCR engines required")
    a, b = [parse(r["raw"]) for r in rows]
    if None in a and None in b:
        return "hold"
    if a == b:
        return "match"
    return "vision"

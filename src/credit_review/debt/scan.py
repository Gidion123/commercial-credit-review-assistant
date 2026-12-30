"""Keep OCR observations separate from verified debt balances."""

import re
from credit_review.auto.decode import words, group
from credit_review.advanced.ocr import ocr


def scan(raw, page, assets, dpi):
    """Return OCR candidates without adding them to contractual payments."""
    result = ocr(raw, page, assets, dpi)
    rows = [words(r) for r in group(result["words"])]
    picks = [
        s
        for s in rows
        if re.search("utang bank|utang sewa|beban keuangan|sebelum beban|penghasilan .*\\d", s)
    ]
    return dict(page=page, dpi=dpi, ms=result["ms"], rows=picks, review_only=True)

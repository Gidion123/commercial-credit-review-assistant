"""Hold clauses that cannot be tied to the requested loan facility."""

import re
from decimal import Decimal


def needs_facility(pages, q, answer):
    """Identify lender matches that still need a specific facility reference."""
    if not answer or not q["bank"]:
        return False
    text = pages[answer["page"] - 1]
    area = text[max(0, answer["pos"] - 1800) : answer["pos"] + 130]
    return bool(re.search(r"\b(?:syndicat(?:ed|ion|e)|sindikasi|club deal)\b", area, re.I))


def corroborates(native, ocr):
    """Check that native and OCR readings support the same result."""
    return bool(
        native
        and ocr
        and native["page"] == ocr["page"]
        and native["op"] == ocr["op"]
        and Decimal(native["value"]) == Decimal(ocr["value"])
    )


def needs_local_check(pages, q, answer):
    """Flag cases where a local passage review is still required."""
    if not needs_facility(pages, q, answer):
        return False
    end = answer["pos"]
    area = pages[answer["page"] - 1][:end]
    headings = list(re.finditer(r"\bPT\.? +Bank +" + re.escape(q["bank"]) + r"\b", area, re.I))
    if not headings:
        return True
    return bool(
        re.search(
            r"\b(?:syndicat(?:ed|ion|e)|sindikasi|club deal)\b", area[headings[-1].start() :], re.I
        )
    )

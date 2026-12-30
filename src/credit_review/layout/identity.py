"""Attach an agreement reference only when the introduction itself names both parties."""

import re
from .reader import LENDERS, match
from .tables import box

INTRO = re.compile(
    r"(?:perjanjian kredit|credit agreement)\s+(?:no\.?|nomor|number)\s*([A-Z0-9][A-Z0-9./-]*[A-Z0-9])\s*$",
    re.I,
)


def agreement(term, history):
    """Attach an agreement only if its introduction identifies both parties."""
    lender = term.get("lender")
    entity = term.get("entity")
    if not lender or not entity or term.get("table") or not term.get("bank"):
        return
    page = term["bank"]["page"]
    rows = [r for _, _, r in history[: term["index"] + 1] if r["page"] == page]
    refs = []
    for j, row in enumerate(rows):
        m = INTRO.search(row["text"])
        if not m or not 0 <= term["bank"]["bounds"][1] - row["bounds"][1] <= 235:
            continue
        if "/" not in m[1] or not any(k.isdigit() for k in m[1]):
            continue
        section = rows[j : j + 3]
        if section[-1]["bounds"][1] - row["bounds"][1] > 39:
            continue
        if any(
            re.search(r"^((PT\.? )?Bank |No\. )|syndicat|sindikasi", v["text"], re.I)
            for v in rows[j + 1 :]
        ):
            continue
        text = " ".join(v["text"] for v in section)
        if not match(re.escape(entity), text) or not match(
            LENDERS.get(lender, re.escape(lender)), text
        ):
            continue
        refs.append(
            dict(reference=m[1], page=page, bounds=box([v["bounds"] for v in section]), text=text)
        )
    if len(refs) == 1:
        return refs[0]

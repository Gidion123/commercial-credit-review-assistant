"""Inspect the whole native text layer and distinguish statement families from notes."""

import re
from hashlib import sha256
from time import perf_counter

import pypdfium2 as pdf
from credit_review.filings.pages import _LOCK
from credit_review.auto.decode import group, words
from credit_review.layout.lines import lines

FAMILIES = {
    "balance": r"laporan posisi keuangan|financial position",
    "income": r"laporan laba rugi|statements? of (?:profit or loss|income)",
    "cash": r"laporan arus kas|statements? of cash flows",
}


def discover(raw, digest):
    """Find primary statement pages throughout the filing before parsing amounts."""
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Revision mismatch")
    start = perf_counter()
    audit = []
    with _LOCK, pdf.PdfDocument(raw) as doc:
        for n in range(1, len(doc) + 1):
            p = doc[n - 1]
            tp = p.get_textpage()
            s = " ".join(tp.get_text_bounded().lower().split())
            tp.close()
            top = s
            mentions = [k for k, pattern in FAMILIES.items() if re.search(pattern, top)]
            nums = len(re.findall(r"\d[.,]\d{3}\b", s))
            candidate = None
            if mentions and nums >= 4:
                rows = group(lines(p))
                title = words([c for r in rows for c in r if c[1] < 255])
                title += " " + words([c for r in rows for c in r if c[1] < 255 and c[0] < 450])
                visible = [k for k, pat in FAMILIES.items() if re.search(pat, title)]
                if len(visible) == 1 and not re.search(
                    r"daftar isi|table of contents|informasi tambahan|supplementary information|laporan auditor independen|entitas induk saja|notes to (?:the )?consolidated financial statements for",
                    title,
                ):
                    candidate = visible[0]
            audit.append(
                dict(page=n, chars=len(s), numbers=nums, mentions=mentions, family=candidate)
            )
            p.close()
    chosen = {}
    for family in FAMILIES:
        ns = [p["page"] for p in audit if p["family"] == family]
        chosen[family] = []
        for n in ns:
            if chosen[family] and n != chosen[family][-1] + 1:
                break
            chosen[family].append(n)
    return dict(
        pages=len(audit),
        sparse=sum(p["chars"] < 100 for p in audit),
        mentions=sum(bool(p["mentions"]) for p in audit),
        chosen=chosen,
        ms=round(1000 * (perf_counter() - start)),
    )

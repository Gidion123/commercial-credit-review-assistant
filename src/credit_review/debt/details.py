"""Locate interest costs, pricing terms and operating evidence in debt notes."""

from .decode import basis, label, note_scale, number, record

import re
from credit_review.auto.decode import group, mid, words
from credit_review.auto.pages import boxes


def expense_detail(raw, pages, scale):
    """Locate supporting finance costs in the disclosed unit."""
    result = {}
    for n in pages:
        rows = group(boxes(raw, n, None, "native"))
        if note_scale(rows) != scale:
            continue
        for i, row in enumerate(rows):
            key = next(
                (
                    k
                    for k, pat in [
                        (
                            "loan_interest",
                            r"beban bunga (?:dari |atas )?(?:pinjaman|h?utang)(?: bank)?",
                        ),
                        ("bond_interest", r"beban bunga (?:dari|atas) obligasi(?: catatan)?"),
                        ("lease_interest", r"bunga atas liabilitas sewa(?: catatan)?"),
                    ]
                    if re.fullmatch(pat, label(row))
                ),
                None,
            )
            if not key:
                continue
            hdr = next(
                (
                    [c for c in h if "2025" in c[4] or "2024" in c[4]]
                    for h in reversed(rows[max(0, i - 10) : i])
                    if "2025" in words(h) and "2024" in words(h)
                ),
                [],
            )
            if len(hdr) != 2 or "2025" not in hdr[0][4] or "2024" not in hdr[1][4]:
                continue
            nums = [c for c in row if c[0] > 300 and number(c[4]) is not None]
            if len(nums) == 2 and all(abs(mid(a) - mid(b)) < 55 for a, b in zip(hdr, nums)):
                result.setdefault(key, []).append(
                    record(n, label(row), nums[0], [c[:4] for c in hdr])
                )
    return {k: v[0] for k, v in result.items() if len(v) == 1}


def rate_detail(raw, hints, scale):
    """Read interest rate details from the candidate note pages."""
    for n in sorted({h["page"] for h in hints}):
        rows = group(boxes(raw, n, None, "native"))
        if note_scale(rows) != scale:
            continue
        for i, row in enumerate(rows):
            if (
                label(row) != "pinjaman bunga tetap"
                or i == 0
                or i + 1 >= len(rows)
                or label(rows[i + 1]) != "pinjaman bunga mengambang"
            ):
                continue
            header = rows[i - 1]
            if words(header) != "2025 2024" or len(header) != 2:
                continue
            pair = {}
            for k, r in zip(["fixed", "floating"], rows[i : i + 2]):
                nums = [c for c in r if number(c[4]) is not None]
                if (
                    len(nums) == 2
                    and all(abs(mid(a) - mid(b)) < 60 for a, b in zip(header, nums))
                    and number(nums[0][4]) >= 0
                ):
                    pair[k] = record(n, label(r), nums[0], [c[:4] for c in header])
            if len(pair) == 2:
                return pair
    return {}


def operating_detail(raw, report):
    """Trace operating figures used in repayment capacity checks."""
    found = {}
    for n in report.get("pages", {}).get("income", []):
        rows = group(boxes(raw, n, None, "native"))
        meta = basis(rows)
        if not meta or meta["scale"] != report.get("scale"):
            continue
        for r in rows:
            k = {
                "laba usaha": "operating",
                "laba operasi": "operating",
                "beban penyusutan dan amortisasi": "depreciation",
            }.get(label(r))
            if not k:
                continue
            anchors = meta["anchors"]
            cells = [
                c
                for c in r
                if number(c[4]) is not None and c[0] > 320 and abs(mid(c) - mid(anchors[0])) < 55
            ]
            if len(cells) == 1:
                found.setdefault(k, []).append(record(n, label(r), cells[0], anchors))
    return {k: v[0] for k, v in found.items() if len(v) == 1}


def enrich(raw, report, notes):
    """Collect supplementary evidence without replacing the original statements."""
    scale = report.get("scale")
    if not scale:
        return {}
    return {
        **expense_detail(raw, notes["expenses"], scale),
        **rate_detail(raw, notes["rates"], scale),
        **operating_detail(raw, report),
    }

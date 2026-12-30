"""Supplement clearly scoped balance-sheet rows only after period and scale checks."""

from collections import defaultdict
import re
from credit_review.debt.decode import BANK, basis, label, mid, number, record, tables


def extra_key(text, section, context):
    """Resolve abbreviated bank rows from the surrounding maturity heading."""
    if text == "bank" and re.search(r"(?:pinjaman|h?utang) jangka panjang", context):
        if section == "cur" and re.search(
            r"jatuh tempo dalam (?:waktu )?(?:satu|1) tahun$", context
        ):
            return "current"
        if section == "long" and re.search(
            r"dikurangi bagian yang jatuh tempo dalam (?:waktu )?(?:satu|1) tahun$", context
        ):
            return "long"
    if section == "cur":
        if text == "jangka panjang" and re.search(
            r"bagian (?:lancar|jangka pendek) (?:atas|dari) " + BANK + r"$", context
        ):
            return "current"
        if re.fullmatch(BANK + " jangka pendek", text):
            return "short"
        if re.fullmatch(BANK + "(?: jangka panjang)?", text) and re.search(
            r"bagian (?:lancar|jangka pendek) (?:atas|dari|jangka panjang)|jatuh tempo dalam (?:waktu )?(?:satu|1) tahun",
            context,
        ):
            return "current"
    return None


def paired(row, anchors):
    """Check that the two period columns support a paired amount."""
    x, y = map(mid, anchors)
    if y - x < 105:
        return
    amounts = []
    for c in row:
        if c[0] < 265:
            continue
        raw = c[4].strip()
        # Some PDFs join an amount and alphanumeric note references.
        m = re.fullmatch(r"(\d{1,3}(?:[.,]\d{3})+)\s+(\d{1,2}[a-z](?:,\d{1,2}[a-z]?)+)", raw)
        token = m[1] if m else raw
        if number(token) is None or number(token) < 0 or len(token) < 4:
            continue
        amounts.append(c[:4] + [token])
    if len(amounts) != 2:
        return
    a, b = amounts
    if not (
        abs(mid(a) - x) <= 65 and abs(mid(b) - y) <= 65 and mid(a) < (x + y) / 2 and b[0] > a[2]
    ):
        return
    if any(c[4].strip() in ("(", ")", "-", "−") and abs(mid(c) - x) < 75 for c in row):
        return
    return a


def supplement(raw, digest, report):
    """Fill missing bank categories only where the section and scale agree."""
    from hashlib import sha256

    if sha256(raw).hexdigest() != digest:
        raise ValueError("Revision mismatch")
    if (report.get("year"), report.get("currency")) != (2025, "IDR"):
        return report
    pages = report["pages"]["balance"]
    parsed = tables(raw, dict(chosen={"balance": pages}))
    candidates = defaultdict(list)
    for n in pages:
        rows = parsed[n]
        b = basis(rows)
        if (
            not b
            or b["scale"] != report["scale"]
            or b["years"] != [2025, 2024]
            or b["currency"] != "IDR"
        ):
            continue
        section = None
        context = []
        for row in rows:
            text = label(row)
            if text in ("liabilitas jangka pendek", "liabilitas lancar"):
                section = "cur"
                context = []
                continue
            if text in ("liabilitas jangka panjang", "liabilitas tidak lancar"):
                # A subordinate heading can complete a current-portion label.
                if (
                    section == "cur"
                    and context
                    and context[-1]
                    in (
                        "bagian jangka pendek dari",
                        "bagian lancar atas",
                        "bagian jangka pendek atas",
                    )
                ):
                    context.append(text)
                    continue
                section = "long"
                context = []
                continue
            if re.match("(total|jumlah) liabilitas", text):
                section = None
                context = []
                continue
            key = extra_key(text, section, " ".join(context[-5:]))
            if key:
                cell = paired(row, b["anchors"])
                if cell:
                    candidates[key].append(
                        record(
                            n,
                            text,
                            cell,
                            b["anchors"],
                            method="section and comparative column",
                            context=context[-5:],
                        )
                    )
            if text:
                if any(number(c[4]) is not None and len(c[4]) >= 4 for c in row):
                    context = []
                else:
                    context.append(text)
    fields = report["fields"].copy()
    for key, items in candidates.items():
        if len(items) == 1 and key not in fields and key not in report["ambiguous"]:
            fields[key] = items[0]
    return dict(report, fields=fields)

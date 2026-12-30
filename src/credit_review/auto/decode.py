"""Read date columns, scale and statement amounts without lookup by issuer."""

import re
from datetime import date
from decimal import Decimal

FIELDS = {
    "CA": "Current assets",
    "TA": "Total assets",
    "CL": "Current liabilities",
    "TL": "Total liabilities",
    "EQ": "Total equity",
}
PATTERNS = {
    "CA": r"(?:jumlah|total) (?:aset|aktiva) lancar|total current assets",
    "TA": r"(?:jumlah|total) (?:aset|aktiva)|total assets",
    "CL": r"(?:jumlah|total) (?:liabilitas|kewajiban) (?:jangka pendek|lancar)|total (?:current|short term) liabilities",
    "TL": r"(?:jumlah|total) (?:liabilitas|kewajiban)|total liabilities",
    "EQ": r"(?:jumlah|total) ekuitas|total equity",
}
MONTHS = {
    "desember": 12,
    "december": 12,
    "september": 9,
    "juni": 6,
    "june": 6,
    "maret": 3,
    "march": 3,
}


def center(c):
    """Locate the midpoint of the cell on the vertical axis."""
    return (c[1] + c[3]) / 2


def mid(c):
    """Locate the midpoint of the cell on the horizontal axis."""
    return (c[0] + c[2]) / 2


def group(cells):
    """Group nearby cells into rows in reading order."""
    rows = []
    for c in sorted(cells, key=center):
        if c[3] - c[1] < 3:
            continue
        if not rows or center(c) - center(rows[-1][0]) > 4.5:
            rows.append([])
        rows[-1].append(c)
    return [sorted(r) for r in rows]


def words(cells):
    """Normalize whitespace and case across a span of cells."""
    return " ".join(" ".join(c[4] for c in cells).lower().split())


def header(rows):
    """Read period and unit evidence from the top of the page."""
    top = [r for r in rows if center(r[0]) < 310]
    s = " ".join(words(r) for r in top)
    if not re.search("posisi keuangan|financial position|balance sheet|neraca", s):
        return None
    if re.search(
        "parent entity only|entitas induk saja|supplementary information|informasi tambahan", s
    ):
        return None
    idr = bool(re.search(r"rupiah|\bidr\b|\brp\b", s))
    usd = bool(re.search(r"dolar|dollar|\busd\b|us\$", s))
    if idr == usd:
        return None
    scales = [
        v
        for pat, v in [
            ("jutaan|millions?", 1000000),
            ("ribuan|thousands?", 1000),
            ("miliar|billions?", 1000000000),
        ]
        if re.search(pat, s)
    ]
    if len(scales) > 1:
        return None
    if not scales and not re.search(
        r"(?:dalam|in) (?:full |satuan |unit )?(?:rupiah|us dollars?|dolar)", s
    ):
        return None
    pairs = []
    for r in top:
        ys = [
            (c, int(y))
            for c in r
            for y in re.findall(r"\b20[0-3]\d\b", c[4])
            if mid(c) > 290 and mid(c) < 810
        ]
        if len(ys) > 2 and len({y for c, y in ys}) > 2:
            return None
        if len(ys) == 2 and mid(ys[1][0]) - mid(ys[0][0]) > 62 and ys[0][1] != ys[1][1]:
            pairs.append(ys)
    if not pairs:
        return None
    cols = pairs[-1]
    dates = []
    for cell, year in cols:
        near = [
            c
            for r in top
            for c in r
            if abs(mid(c) - mid(cell)) < 56 and abs(center(c) - center(cell)) < 45
        ]

        def days(text):
            """Recognize date tokens in the statement header."""
            found = set()
            for m, month in MONTHS.items():
                for a, b in re.findall(
                    r"(?:(\d{1,2}) " + m + r"\b|\b" + m + r" (\d{1,2})\b)", text
                ):
                    if int(a or b) in [30, 31]:
                        found.add((month, int(a or b)))
            return found

        ds = days(words(near)) or days(s)
        if len(ds) != 1:
            return None
        try:
            dates.append(date(year, *ds.pop()).isoformat())
        except ValueError:
            return None
    return dict(
        dates=dates,
        scope="Consolidated" if re.search("konsolidasi|consolidated", s) else "Unconfirmed",
        date_conflict=bool(days(s) - {(int(d[5:7]), int(d[-2:])) for d in dates}),
        currency="IDR" if idr else "USD",
        scale=scales[0] if scales else 1,
        columns=[round(mid(c)) for c, y in cols],
        year_boxes=[c[:4] for c, y in cols],
    )


def number(s):
    """Parse grouped digits without interpreting a note reference as an amount."""
    if not re.fullmatch(
        r"(?:[1-9]\d{0,2}(?:\.\d{3})+|[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d{0,2}(?: \d{3})+|[1-9]\d{3,})",
        s.strip(),
    ):
        return None
    return re.sub(r"\D", "", s)


def sides(row):
    """Recover the two label regions surrounding a numeric row."""
    return [
        re.sub(
            "[^a-z]+", " ", words([c for c in row if cond(c) and re.search("[a-zA-Z]", c[4])])
        ).strip()
        for cond in (lambda c: c[0] < 315, lambda c: c[0] > 610)
    ]


def extract(cells, n, sections=True):
    """Decode paired balances and retain the originating page."""
    rows = group(cells)
    meta = header(rows)
    if not meta:
        return None, {}
    hits = {}
    for i, row in enumerate(rows):
        nums = [c for c in row if c[0] >= 260 and number(c[4])]
        if len(nums) != 2 or nums[0][2] >= nums[1][0]:
            continue
        if any(abs(mid(c) - x) > 84 for c, x in zip(nums, meta["columns"])):
            continue
        if any(re.fullmatch(r"[-−()]", c[4].strip()) and c[0] >= 265 for c in row):
            continue
        labels = sides(row)
        keys = {k for k, pat in PATTERNS.items() if any(re.fullmatch(pat, a) for a in labels)}
        mechanism = "label"
        if sections and not keys and i and center(row[0]) - center(rows[i - 1][0]) < 18:
            before = sides(rows[i - 1])
            if (
                before == ["total liabilitas", "total current"]
                and labels == ["jangka pendek", "liabilities"]
                and not any(number(c[4]) for c in rows[i - 1])
            ):
                keys.add("CL")
                mechanism = "wrapped label"
        if sections and not keys and not any(labels) and i + 1 < len(rows):
            after = sides(rows[i + 1])
            previous = [sides(r) for r in rows[:i]]
            for k, start, end in [
                ("CA", "aset lancar", "aset tidak lancar"),
                ("CL", "liabilitas jangka pendek", "liabilitas jangka panjang"),
            ]:
                if (
                    end in after
                    and any(start in a for a in previous)
                    and center(rows[i + 1][0]) - center(row[0]) < 55
                ):
                    keys.add(k)
                    mechanism = "section boundary"
        if len(keys) != 1:
            continue
        k = keys.pop()
        if (
            k in ("TL", "TA", "EQ")
            and i + 1 < len(rows)
            and center(rows[i + 1][0]) - center(row[0]) < 16
            and re.search(r"^jangka |^dan ekuitas|^tidak lancar|^yang dapat", sides(rows[i + 1])[0])
        ):
            continue
        hits.setdefault(k, []).append(
            dict(
                page=n,
                values=[number(c[4]) for c in nums],
                boxes=[c[:4] for c in nums],
                method=mechanism,
            )
        )
    return meta, {k: vs[0] for k, vs in hits.items() if len(vs) == 1}


def assemble(pages, sections=True):
    """Combine page results only where the period and row evidence support a match."""
    fields = {}
    headers = {}
    reasons = []
    for n, cells in pages.items():
        h, rows = extract(cells, int(n), sections)
        if not h:
            reasons.append(f"Page {n} has unresolved headings, dates or units")
            continue
        if h["scope"] != "Consolidated":
            reasons.append(f"Page {n} lacks a consolidated heading")
        if h["date_conflict"]:
            reasons.append(f"Page {n} has conflicting header and column dates")
        headers[str(n)] = h
        for k, r in rows.items():
            fields.setdefault(k, []).append(r)
    unique = {k: r[0] for k, r in fields.items() if len(r) == 1}
    if len(unique) != 5:
        reasons.append(
            "Missing or ambiguous rows · " + ", ".join(FIELDS[k] for k in FIELDS if k not in unique)
        )
    bases = {(tuple(h["dates"]), h["currency"], h["scale"]) for h in headers.values()}
    meta = {}
    if len(bases) == 1:
        dates, currency, scale = bases.pop()
        meta = dict(dates=list(dates), currency=currency, scale=scale)
    else:
        unique = {}
        reasons.append("No consistent reporting basis")
    if len({h["scope"] for h in headers.values()}) > 1:
        unique = {}
        reasons.append("Mixed reporting scopes")
    ratios = []
    bridge = {}
    if not meta or not unique:
        return dict(**meta, headers=headers, fields={}, reasons=reasons, ratios=[], bridge={})
    for n, cells in pages.items():
        if str(n) not in headers:
            continue
        for row in group(cells):
            if "dana syirkah temporer" not in sides(row):
                continue
            nums = [c for c in row if c[0] >= 260 and number(c[4])]
            if len(nums) == 2 and all(
                abs(mid(c) - x) < 84 for c, x in zip(nums, headers[str(n)]["columns"])
            ):
                bridge = dict(
                    page=int(n),
                    values=[number(c[4]) for c in nums],
                    boxes=[c[:4] for c in nums],
                    method="temporary syirkah funds",
                )
                reasons.append("Additional funding category requires review")

    if all(k in unique for k in ("TA", "TL", "EQ")):
        for j in range(2):
            a, liabilities, e = [Decimal(unique[k]["values"][j]) for k in ("TA", "TL", "EQ")]
            if a != liabilities + e + (Decimal(bridge["values"][j]) if bridge else 0):
                reasons.append(f"Balance check failed for {meta['dates'][j]}")
    if not reasons:
        for j in range(2):
            ca, cl, ta, tl = [Decimal(unique[k]["values"][j]) for k in ("CA", "CL", "TA", "TL")]
            if cl <= 0 or ca > ta or cl > tl:
                reasons.append("Inconsistent subtotals")
            else:
                ratios.append(str(round(ca / cl, 3)))
    return dict(
        **meta,
        bridge=bridge,
        headers=headers,
        fields=unique,
        reasons=reasons,
        ratios=[] if reasons else ratios,
    )

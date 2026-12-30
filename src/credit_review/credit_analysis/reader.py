"""FY paired statement decoder. Keep the sign and declared scale on every row."""

import re
from credit_review.auto.decode import group, mid, center, words
from credit_review.auto.pages import boxes

CORE = ("sales", "pbt", "profit", "cfo", "closing")
NAMES = {
    "sales": "Revenue",
    "pbt": "Profit before income tax",
    "profit": "Net profit",
    "cost": "Finance costs",
    "tax": "Income tax",
    "cfo": "Operating cash flow",
    "opening": "Opening cash",
    "closing": "Closing cash",
    "cash": "Balance sheet cash",
    "liabilities": "Total liabilities",
    "equity": "Total equity",
}


def signed(text):
    """Interpret parentheses and other supported signs in reported amounts."""
    s = text.strip().replace("−", "-")
    if s.startswith("(-") or s.count("(") > 1 or s.count(")") > 1:
        return None
    if s.startswith("(") != s.endswith(")"):
        return None
    digits = s.strip("()").removeprefix("-")
    if not re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+|\d{4,})", digits):
        return None
    return str(int(re.sub("[.,]", "", digits)) * (-1 if s.startswith(("(", "-")) else 1))


def basis(rows):
    """Infer the reporting basis, years and scale from statement headers."""
    top = [r for r in rows if center(r[0]) < 320]
    s = " ".join(words(r) for r in top)
    if not re.search("konsolidasi|consolidated", s) or re.search(
        "parent only|entitas induk saja", s
    ):
        return
    if not re.search("31 (?:desember|december)|december 31", s):
        return
    if re.search("september|march|maret|juni |june |six months|nine months", s):
        return
    idr = "rupiah" in s
    usd = bool(re.search(r"us\$|dolar|dollar", s))
    if idr == usd:
        return
    scales = [
        v
        for pat, v in [
            ("ribuan|thousands?", 1000),
            (r"\bjuta(?:an)?\b|millions?", 1000000),
            ("miliar|billions?", 1000000000),
        ]
        if re.search(pat, s)
    ]
    if len(scales) > 1 or (
        not scales and not re.search(r"(?:dalam|in) (?:satuan |full )?(?:rupiah|us dollars?)", s)
    ):
        return
    options = []
    for row in top:
        years = [
            (int(y), c)
            for c in row
            for y in re.findall(r"\b20[0-3]\d\b", c[4])
            if 260 < mid(c) < 815
        ]
        if len({v for v, c in years}) > 2:
            return
        if (
            len(years) == 2
            and mid(years[1][1]) - mid(years[0][1]) > 60
            and years[0][0] > years[1][0]
        ):
            options.append(years)
    if not options:
        return
    ys = options[-1]
    return dict(
        years=[y for y, c in ys],
        currency="IDR" if idr else "USD",
        scale=scales[0] if scales else 1,
        anchors=[c[:4] for y, c in ys],
        marked=bool(re.search(r"\*|restated|disajikan kembali", s)),
    )


def label(r):
    """Reconstruct the label associated with a numeric row."""
    return re.sub(
        "[^a-z]+", " ", words([c for c in r if c[0] < 330 and re.match("[a-zA-Z]", c[4])])
    ).strip()


def field(kind, text):
    """Map a statement-specific label to a supported financial field."""
    if kind == "income":
        pats = {
            "sales": r"penjualan dan pendapatan usaha|penjualan pendapatan jasa dan usaha lainnya|(?:penjualan|pendapatan)(?: usaha)?(?: neto| bersih| net)?",
            "pbt": r"(?:laba|rugi|laba rugi|rugi laba) sebelum (?:beban )?pajak(?: penghasilan)?(?: badan)?",
            "profit": r"(?:laba|rugi|laba rugi|rugi laba)(?: neto| bersih)? (?:tahun berjalan|tahun ini|periode berjalan|tahun bersangkutan)|laba bersih|laba neto",
            "cost": r"(?:beban|biaya) (?:keuangan|pendanaan|bunga)",
            "tax": r"(?:total )?(?:beban )?pajak penghasilan(?: badan)?(?: neto| bersih)?",
        }
    elif kind == "cash":
        pats = {
            "cfo": r"(?:arus )?kas (?:bersih|neto)(?: yang)?(?: diperoleh| dihasilkan| digunakan| diterima)?(?: dari| untuk)?(?: aktivitas| kegiatan)? operasi",
            "opening": r"(?:saldo )?kas dan (?:setara kas|bank)(?: pada| di)? awal (?:tahun|periode)",
            "closing": r"(?:saldo )?kas dan (?:setara kas|bank)(?: pada| di)? akhir (?:tahun|periode)",
        }
    else:
        pats = {
            "cash": r"kas dan (?:setara kas|bank)",
            "liabilities": r"(?:jumlah|total) liabilitas",
            "equity": r"(?:jumlah|total) ekuitas",
        }
    return next((k for k, p in pats.items() if re.fullmatch(p, text)), None)


def decode_page(rows, kind, n, wrap):
    """Decode one statement page and retain the origin of each row."""
    meta = basis(rows)
    if not meta:
        return {}, []
    records = []
    for i, row in enumerate(rows):
        if center(row[0]) <= max(center(c) for c in meta["anchors"]) + 4:
            continue
        nums = [c for c in row if c[0] >= 255 and signed(c[4]) is not None]
        if len(nums) != 2 or nums[0][2] >= nums[1][0]:
            continue
        if any(abs(mid(c) - mid(anchor)) > 90 for c, anchor in zip(nums, meta["anchors"])):
            continue
        if any(c[4].strip() in ["(", ")", "-", "−"] and c[0] >= 265 for c in row):
            continue
        text = label(row)
        candidates = [text]
        if wrap:
            for j in [i - 1, i + 1]:
                if not 0 <= j < len(rows):
                    continue
                other = rows[j]
                if abs(center(row[0]) - center(other[0])) > 21 or any(signed(c[4]) for c in other):
                    continue
                candidates.append(
                    " ".join([label(other), text] if j < i else [text, label(other)]).strip()
                )
        matches = {field(kind, c): c for c in candidates if field(kind, c)}
        if "pbt" in matches and "tax" in matches and matches["pbt"].startswith("laba sebelum"):
            matches.pop("tax")
        if len(matches) != 1:
            continue
        key, desc = matches.popitem()
        if (
            key in ("liabilities", "equity")
            and i + 1 < len(rows)
            and re.match(r"(jangka|dan ekuitas|yang dapat|diatribusikan)", label(rows[i + 1]))
        ):
            continue
        records.append(
            dict(
                field=key,
                label=desc,
                page=n,
                values=[signed(c[4]) for c in nums],
                boxes=[c[:4] for c in nums],
                family=kind,
            )
        )
    return meta, records


def tables(raw, search):
    """Collect positioned rows for pages returned by statement discovery."""
    return {n: group(boxes(raw, n, None, "native")) for ns in search["chosen"].values() for n in ns}


def extract(search, parsed, wrap=True):
    """Assemble a comparable two-year record from the candidate pages."""
    found = {}
    headers = {}
    for kind, ns in search["chosen"].items():
        for n in ns:
            meta, rows = decode_page(parsed[n], kind, n, wrap)
            if meta:
                headers[str(n)] = meta
            for r in rows:
                found.setdefault(r["field"], []).append(r)
    sales = found.get("sales", [])
    if (
        len(sales) == 2
        and sales[0]["page"] == sales[1]["page"]
        and sales[0]["label"] == "penjualan"
        and sales[1]["label"] in ["penjualan bersih", "penjualan neto"]
    ):
        # Accept net sales only if the separately reported component explains the difference.
        page = parsed[sales[0]["page"]]
        components = [r for r in page if label(r) == "penjualan konsinyasi bersih"]
        if len(components) == 1:
            amounts = [
                signed(c[4]) for c in components[0] if c[0] >= 255 and signed(c[4]) is not None
            ]
            if len(amounts) == 2 and all(
                int(x) + int(y) == int(z)
                for x, y, z in zip(sales[0]["values"], amounts, sales[1]["values"])
            ):
                found["sales"] = [sales[1]]
    fields = {
        k: v[0]
        for k, v in found.items()
        if len(v) == 1
        or (
            k == "profit"
            and len({tuple(r["values"]) for r in v}) == 1
            and len({r["label"] for r in v}) == 1
        )
    }
    signatures = {(tuple(m["years"]), m["currency"], m["scale"]) for m in headers.values()}
    if len(signatures) != 1:
        return dict(
            fields={},
            headers=headers,
            basis=None,
            issue="Conflicting or unreadable reporting basis",
        )
    years, currency, scale = signatures.pop()
    return dict(
        fields=fields,
        headers=headers,
        basis=dict(years=list(years), currency=currency, scale=scale),
        issue=None,
    )

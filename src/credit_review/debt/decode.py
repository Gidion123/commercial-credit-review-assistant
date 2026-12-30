"""Conservative FY2025 statement and undiscounted cash-flow extraction."""

import re
from credit_review.auto.decode import group, words, mid, center
from credit_review.auto.pages import boxes
from credit_review.credit_analysis.reader import (
    tables,
    basis as annual_basis,
    label as plain_label,
    signed,
)
from credit_review.credit_analysis.locate import discover

BANK = r"(?:h?utang|pinjaman|kredit) bank"
LEASE = r"(?:liabilitas|h?utang) sewa"


def label(row):
    """Recover the label associated with the debt row."""
    return plain_label([c[:4] + [c[4].lstrip("-–• ")] for c in row])


def basis(rows):
    """Read the statement period and scale before accepting balances."""
    meta = annual_basis(rows)
    if meta:
        return meta
    top = words([c for r in rows[:12] for c in r])
    if (
        "konsolidasian" in top
        and "31 desember 2025" in top
        and "miliaran rupiah" in top
        and "induk saja" not in top
    ):
        for row in rows[:12]:
            years = [c for c in row if c[4] in ("2025", "2024")]
            if (
                [c[4] for c in years] == ["2025", "2024"]
                and mid(years[0]) > 500
                and mid(years[1]) - mid(years[0]) > 65
            ):
                return dict(
                    years=[2025, 2024],
                    currency="IDR",
                    scale=1000000000,
                    anchors=[c[:4] for c in years],
                )
    if (
        "konsolidasian" not in top
        or "31 desember" not in top
        or "induk saja" in top
        or "dollar" in top
    ):
        return
    for i, row in enumerate(rows[:11]):
        years = [c for c in row if c[4] in ("2025", "2024")]
        if [c[4] for c in years] != ["2025", "2024"] or i + 1 >= len(rows):
            continue
        millions = [c for c in rows[i + 1] if c[4].lower() == "rp juta/"]
        if len(millions) == 2 and all(abs(mid(c) - mid(y)) < 25 for c, y in zip(millions, years)):
            return dict(
                years=[2025, 2024], currency="IDR", scale=1000000, anchors=[c[:4] for c in years]
            )
        units = [c for c in rows[i + 1] if re.fullmatch(r"rp ['’]000", c[4].lower())]
        if len(units) == 2 and all(abs(mid(c) - mid(y)) < 25 for c, y in zip(units, years)):
            return dict(
                years=[2025, 2024], currency="IDR", scale=1000, anchors=[c[:4] for c in years]
            )


def number(text):
    """Parse a printed debt amount with its sign."""
    if re.fullmatch(r"\(?\d{1,3}\)?", text) and text.startswith("(") == text.endswith(")"):
        return -int(text[1:-1]) if text.startswith("(") else int(text)
    s = signed(text)
    return int(s) if s is not None else None


def record(n, name, c, anchors, **kw):
    """Retain the source page and column evidence alongside a value."""
    return dict(
        page=n, label=name, value=number(c[4]), printed=c[4], boxes=[c[:4]], anchors=anchors, **kw
    )


def classify(kind, text, section):
    """Classify borrowings by statement type and maturity section."""
    if kind == "balance":
        if re.fullmatch(BANK + " jangka pendek", text):
            return "short"
        if re.fullmatch(
            BANK + "(?: jangka panjang)?(?: yang)? jatuh tempo dalam (?:waktu )?satu tahun", text
        ):
            return "current"
        if re.fullmatch(BANK + " jangka panjang(?: .*)?", text) and section == "long":
            return "long"
        if re.fullmatch(LEASE + "(?: .*)?", text) or re.fullmatch(
            "bagian lancar atas " + LEASE, text
        ):
            if section:
                return "lease_" + section
    if kind == "income":
        if re.fullmatch("(?:biaya|beban) (?:keuangan|pendanaan|bunga)", text):
            return "cost"
        if re.fullmatch(
            "(?:laba|rugi|laba rugi|laba usaha) sebelum (?:beban )?pajak(?: penghasilan)?", text
        ):
            return "pbt"
    if kind == "cash":
        if text == "pembayaran bunga":
            return "paid"
        if re.fullmatch("pembayaran (?:beban )?bunga dan .+", text):
            return "paid_mixed"


def statement(rows, n, kind, meta, wrap):
    """Collect debt rows from a statement page, including wrapped labels."""
    section = None
    out = []
    anchors = meta["anchors"]
    prev = []
    for i, row in enumerate(rows):
        if center(row[0]) <= max(center(c) for c in anchors) + 4:
            continue
        text = label(row)
        if text in ("panjang", "pendek") and i and label(rows[i - 1]) == "liabilitas jangka":
            text = "liabilitas jangka " + text
        if kind == "income" and text in ("beban keuangan", "biaya keuangan"):
            row = [
                c[:4] + [c[4].split()[0]] if re.fullmatch(r"\([\d,.]+\) \d+(?:,\d+)+", c[4]) else c
                for c in row
            ]
        if text in ("liabilitas jangka panjang", "liabilitas tidak lancar"):
            section = "long"
            prev = []
            continue
        if text in ("liabilitas jangka pendek", "liabilitas lancar"):
            section = "cur"
            prev = []
            continue
        if prev and center(row[0]) - prev[-1][0] > 25:
            prev = []
        cells = [
            c
            for c in row
            if c[0] >= 265 and (number(c[4]) is not None or re.search(r"\d[.,]\d{3}", c[4]))
        ]
        if not cells:
            if text:
                prev.append((center(row[0]), text))
            continue
        if kind == "balance" and wrap and re.fullmatch(BANK, text):
            prior = " ".join(label(r) for r in rows[max(0, i - 6) : i])
            if section == "cur" and re.search(
                "bagian jangka pendek dari|jatuh tempo dalam (?:waktu )?satu tahun", prior
            ):
                outkey = "current"
            elif section == "long" and re.search(
                "bagian jangka panjang dari|dikurangi bagian", prior
            ):
                outkey = "long"
            else:
                outkey = None
        else:
            outkey = None
        names = [text]
        if wrap:
            for _, part in reversed(prev[-4:]):
                names.append((part + " " + names[-1]).strip())
        prev = []
        pick = [
            c
            for c in cells
            if abs(mid(c) - mid(anchors[0])) <= 65
            and mid(c) < (mid(anchors[0]) + mid(anchors[1])) / 2
        ]
        if len(pick) != 1 or number(pick[0][4]) is None:
            continue
        if any(
            c[0] >= 265 and c[4] in ["(", ")", "−", "-"] and abs(mid(c) - mid(anchors[0])) < 80
            for c in row
        ):
            continue
        for desc in names:
            key = outkey or classify(kind, desc, section)
            if key:
                out.append((key, record(n, desc, pick[0], anchors)))
                break
    return out


def note_scale(rows):
    """Read the note’s own scale independently of the main statement."""
    text = words([c for r in rows[:13] for c in r])
    if "rp juta/" in text and "konsolidasi" in text and "dollar" not in text:
        return 1000000
    if "rupiah" not in text or "dollar" in text or "konsolidasi" not in text:
        return
    for pattern, val in [
        ("ribuan|thousands", 1000),
        (r"\bjuta(?:an)?\b|millions", 1000000),
        ("miliar|billions", 1000000000),
    ]:
        if re.search(pattern, text):
            return val
    if re.search("dalam (?:satuan )?rupiah", text):
        return 1


def time_buckets(rows, n, scale):
    """Recognize explicit calendar or split first-year columns before aggregating."""
    s = words([c for row in rows for c in row])
    monthly = "3 months" in s and "1 year" in s and "5 years" in s and "total" in s
    annual = "arus kas" in s and "2026 2027 2028 2029" in s and "tidak didiskonto" in s
    if not monthly and not annual:
        return None
    if monthly and not ("tingkat bunga" in s or "interest rate" in s):
        return []
    found = []
    window = False
    seen_year = False
    for i, row in enumerate(rows):
        txt = words(row)
        if any(re.fullmatch("(?:31 desember )?2025", c[4].lower()) for c in row):
            seen_year = True
        if annual and "2026 2027 2028 2029" in txt:
            header = [c for c in row if c[4] == "2026"]
            window = True
            continue
        if (
            monthly
            and "1 tahun/" in txt
            and ("bulan" in txt or (i and "bulan" in words(rows[i - 1])))
        ):
            header = [c for c in row if re.fullmatch("(1 tahun|1 bulan|bulan)/", c[4].lower())]
            window = True
            continue
        if not window or not seen_year or not header:
            continue
        if any(re.fullmatch("(?:31 desember )?2024", c[4].lower()) for c in row):
            break
        x = label(row)
        if x == "waktu satu tahun" and i >= 2 and label(rows[i - 2]) == "utang bank jangka panjang":
            x = "utang bank jangka panjang"
        key = {
            "utang bank jangka pendek": "due_short",
            "utang bank jangka panjang": "due_long",
            "liabilitas sewa": "due_lease",
        }.get(x)
        if not key:
            continue
        cells = [c for c in row if c[0] >= 325 and number(c[4]) is not None]
        if annual:
            if (
                len(cells) < 3
                or number(cells[0][4]) < 0
                or any(number(c[4]) >= 0 for c in cells[1:])
            ):
                continue
            total, parts = cells[1], cells[2:]
            if abs(mid(parts[0]) - mid(header[0])) > 31:
                continue
            current = parts[:1]
        else:
            if len(cells) < 2:
                continue
            if "carrying" in s and "amount" in s:
                cells = [c for c in cells if c[0] < 790]
                if len(cells) < 2:
                    continue
            if any(number(c[4]) < 0 for c in cells):
                continue
            total, parts = cells[-1], cells[:-1]
            if total[0] < 690:
                continue
            current = [c for c in parts if mid(c) < mid(header[-1]) + 32]
        if not current or sum(number(c[4]) for c in parts) != number(total[4]):
            continue
        rec = record(
            n,
            x,
            current[0],
            [c[:4] for c in header],
            total=number(total[4]),
            components=[number(c[4]) for c in parts],
        )
        rec.update(
            boxes=[c[:4] for c in current],
            value=sum(number(c[4]) for c in current),
            printed=" + ".join(c[4] for c in current),
        )
        found.append((key, rec))
    return found


def schedule(rows, n, scale):
    """Extract contractual payment buckets from an eligible maturity note."""
    unit = note_scale(rows)
    if not unit and "konsolidasi" in words([c for r in rows[:6] for c in r]):
        if any(
            "dalam jutaan rupiah" in words(r) and "in millions of rupiah" in words(r) for r in rows
        ):
            unit = 1000000
    if unit != scale:
        return []
    split = time_buckets(rows, n, scale)
    if split is not None:
        return split
    s = words([c for r in rows for c in r])
    if not re.search(
        "contractual.{0,110}maturity for its financial liabilities|contractual payments|undiscounted|didiskonto|contractual maturit|jatuh tempo kontraktual",
        s,
    ):
        return []
    for i, row in enumerate(rows):
        heading = next(
            (
                c
                for c in row
                if 250 < c[0] < 650
                and re.fullmatch(
                    r"(?:di bawah |waktu |kurang dari |dalam |<)?(?:1|satu) tahun(?:/year|/)?",
                    c[4].lower(),
                )
            ),
            None,
        )
        if not heading:
            continue
        region = rows[max(0, i - 7) : i + 5]
        dates = [c for r in region for c in r if "2025" in c[4] and "2024" not in c[4]]
        if not dates:
            continue
        region_text = words([c for r in region for c in r])
        if not re.search(
            r"kurang dari|di bawah|within 1 year|less than|below 1 year|<1 year|up to 1 year",
            region_text,
        ):
            continue
        has_total = (
            any(
                re.fullmatch("total/?|jumlah/?|jumlah/total", c[4].lower())
                for r in region
                for c in r
            )
            or "1-2 tahun/years" in region_text
            or (
                "carrying" in region_text
                and "contractual" in region_text
                and "cash flows" in region_text
            )
        )
        found = []
        for j, r in enumerate(rows[i + 1 : i + 24], i + 1):
            if re.search(r"\b2024\b|1 tahun/", words(r)):
                break
            nums = [c for c in r if c[0] > 266 and number(c[4]) is not None]
            if not nums or any(number(c[4]) < 0 for c in nums):
                continue
            x = label(r)
            if x in ("pendek", "panjang", "jangka pendek", "jangka panjang"):
                x = label(rows[j - 1]) + " " + x
            key = next(
                (
                    key
                    for key, pat in [
                        ("due_short", BANK + " jangka pendek"),
                        ("due_long", BANK + " jangka panjang"),
                        ("due_lease", LEASE),
                        ("due_bank", BANK),
                    ]
                    if re.fullmatch(pat, x)
                ),
                None,
            )
            if not key:
                continue
            bucket = [c for c in nums if abs(mid(c) - mid(heading)) < 45]
            if len(bucket) != 1:
                continue
            ix = nums.index(bucket[0])
            if not has_total:
                if ix == 0 and "within 1 year" in region_text:
                    found.append(
                        (
                            key,
                            record(
                                n,
                                x,
                                bucket[0],
                                [heading[:4], dates[-1][:4]],
                                total=None,
                                components=[],
                            ),
                        )
                    )
                continue
            if len(nums) < 2:
                continue
            if ix == 0:
                total, parts = nums[-1], nums[:-1]
            else:
                total, parts = nums[ix - 1], nums[ix:]
            if sum(number(c[4]) for c in parts) != number(total[4]):
                continue
            found.append(
                (
                    key,
                    record(
                        n,
                        x,
                        bucket[0],
                        [heading[:4], dates[-1][:4]],
                        total=number(total[4]),
                        components=[number(c[4]) for c in parts],
                    ),
                )
            )
        if found:
            return found
    return []


def decode(raw, digest, notes, wrap=True):
    """Combine statement balances and note schedules without conflating them."""
    loc = discover(raw, digest)
    parsed = tables(raw, loc)
    possible = []
    scale = set()
    for kind, ns in loc["chosen"].items():
        for n in ns:
            rows = parsed[n]
            meta = basis(rows)
            if not meta:
                continue
            if meta["years"] != [2025, 2024] or meta["currency"] != "IDR":
                return dict(fields={}, issue="Period or currency mismatch")
            scale.add(meta["scale"])
            possible.extend(statement(rows, n, kind, meta, wrap))
    if len(scale) != 1:
        return dict(fields={}, issue="Unknown or inconsistent units")
    unit = scale.pop()
    for item in notes[:5]:
        n = item["page"]
        possible.extend(schedule(group(boxes(raw, n, None, "native")), n, unit))
    found = {}
    for key, item in possible:
        found.setdefault(key, []).append(item)
    return dict(
        year=2025,
        currency="IDR",
        scale=unit,
        fields={k: v[0] for k, v in found.items() if len(v) == 1},
        ambiguous=[k for k, v in found.items() if len(v) > 1],
        pages=loc["chosen"],
    )

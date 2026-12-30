"""Read paired annual figures from positioned cells without consulting issuer registers."""

import re
from hashlib import sha256
from time import perf_counter

import pypdfium2 as pdf

from credit_review.auto import decode
from credit_review.credit_analysis import locate, reader
from credit_review.service import ROOT

NAMES = {
    "CA": "Current assets",
    "CL": "Current liabilities",
    "TA": "Total assets",
    "TL": "Total liabilities",
    "EQ": "Total equity",
    "sales": "Revenue",
    "profit": "Net profit",
    "cfo": "Operating cash flow",
}


def normalized(rows):
    """Repair spaced header digits and letter-spaced totals without rewriting amounts."""
    fixed = []
    for row in rows:
        cleaned = []
        for cell in row:
            text = cell[4].strip()
            if re.fullmatch(r"2 0 [0-3] [0-9]", text):
                text = text.replace(" ", "")
            if re.fullmatch(r"T O T A L A S E T", text.upper()):
                text = "Total aset"
            if re.fullmatch(r"T O T A L A S S E T S", text.upper()):
                text = "Total assets"
            cleaned.append([*cell[:4], text])
        fixed.append(cleaned)
    return fixed


def paired_pages(search, parsed):
    """Recover a clearly aligned pair even when currency or scope needs confirmation."""
    signatures = set()
    matches = {}
    scopes = set()
    for family, ns in search["chosen"].items():
        for n in ns:
            rows = parsed[n]
            top = [row for row in rows if decode.center(row[0]) < 290]
            title = " ".join(decode.words(row) for row in top)
            if not re.search(r"31 (?:desember|december)|december 31", title) or re.search(
                r"interim|juni|september|maret|june|march|informasi tambahan|parent entity|entitas induk saja|supplementary",
                title,
            ):
                continue
            anchors = None
            for row in top:
                cells = [
                    c for c in row if re.fullmatch(r"20[0-3]\d", c[4]) and 280 < decode.mid(c) < 790
                ]
                if (
                    len(cells) == 2
                    and int(cells[0][4]) == 1 + int(cells[1][4])
                    and decode.mid(cells[1]) - decode.mid(cells[0]) > 60
                ):
                    anchors = cells
            if not anchors:
                continue
            years = tuple(int(c[4]) for c in anchors)
            units = re.findall(r"ribuan|thousands?|jutaan?|millions?|miliar|billions?", title)
            if units or re.search(r"dollar|dolar|usd|us\$", title):
                return None, {}
            signature = (
                years,
                "IDR" if re.search(r"rupiah|\brp\b", title) else None,
                1 if "rupiah" in title else None,
            )
            signatures.add(signature)
            scopes.add(
                "Consolidated" if re.search("konsolidasi|consolidated", title) else "Unconfirmed"
            )
            for i, row in enumerate(rows):
                if decode.center(row[0]) <= decode.center(anchors[0]) + 4:
                    continue
                nums = [c for c in row if c[0] >= 250 and reader.signed(c[4]) is not None]
                if (
                    len(nums) != 2
                    or nums[0][2] >= nums[1][0]
                    or any(abs(decode.mid(a) - decode.mid(c)) > 88 for a, c in zip(anchors, nums))
                ):
                    continue
                if any(c[4].strip() in ("(", ")", "-", "−") and c[0] >= 250 for c in row):
                    continue
                left, right = decode.sides(row)
                labels = [left, right]
                if (
                    i
                    and decode.center(row[0]) - decode.center(rows[i - 1][0]) < 24
                    and not any(reader.signed(c[4]) for c in rows[i - 1])
                ):
                    labels += [
                        (a + " " + b).strip() for a, b in zip(decode.sides(rows[i - 1]), labels)
                    ]
                patterns = {
                    "income": {
                        "sales": r"pendapatan(?: usaha| bersih| neto)?|penjualan (?:neto|bersih)|net sales|revenues",
                        "profit": r"(?:laba|rugi|penghasilan)(?: bersih| neto)? tahun berjalan|(?:net income|profit|loss) for the (?:current )?year",
                    },
                    "cash": {
                        "cfo": r"(?:arus )?kas (?:bersih|neto).* aktivitas operasi|net cash .* operating activities"
                    },
                    "balance": decode.PATTERNS,
                }[family]
                keys = {
                    k
                    for k, pattern in patterns.items()
                    for text in labels
                    if re.fullmatch(pattern, text)
                }
                if len(keys) == 1:
                    key = keys.pop()
                    if (
                        key in ("TA", "TL", "EQ")
                        and i + 1 < len(rows)
                        and re.match(r"jangka|dan ekuitas|yang dapat", reader.label(rows[i + 1]))
                    ):
                        continue
                    matches.setdefault(key, []).append(
                        dict(
                            page=n,
                            values=[reader.signed(c[4]) for c in nums],
                            boxes=[c[:4] for c in nums],
                        )
                    )
    if len(scopes) != 1 or len({s[0] for s in signatures}) != 1:
        return None, {}
    years, currency, scale = next(iter(signatures))
    basis = dict(
        years=list(years),
        currency=currency if all(s[1] for s in signatures) else None,
        scale=scale if all(s[2] for s in signatures) else None,
        scope=scopes.pop(),
    )
    fields = {k: v[0] for k, v in matches.items() if len({tuple(r["values"]) for r in v}) == 1}
    return basis, fields


def candidates(search, parsed, adaptive=True):
    """Combine statement readers only when dates, units and consolidated scope agree."""
    data = {n: normalized(rows) if adaptive else rows for n, rows in parsed.items()}
    record = reader.extract(search, data, wrap=adaptive)
    basis = record["basis"]
    if adaptive and not basis and not record["headers"]:
        return paired_pages(search, data)
    if not basis or basis["years"][0] != basis["years"][1] + 1:
        return None, {}
    fields = {k: v for k, v in record["fields"].items() if k in ("sales", "profit", "cfo")}
    for n in search["chosen"]["balance"]:
        header, hits = decode.extract([c for row in data[n] for c in row], n)
        if (
            header
            and header["scope"] == "Consolidated"
            and not header["date_conflict"]
            and all(header[k] == basis[k] for k in ("currency", "scale"))
            and header["dates"] == [f"{y}-12-31" for y in basis["years"]]
        ):
            for k, v in hits.items():
                fields[k] = None if k in fields else v
    if adaptive and "sales" not in fields:
        net = []
        for n in search["chosen"]["income"]:
            _, rows = reader.decode_page(data[n], "income", n, True)
            net.extend(
                v
                for v in rows
                if v["field"] == "sales"
                and v["label"]
                in ("penjualan neto", "penjualan bersih", "pendapatan neto", "pendapatan bersih")
            )
        if len(net) == 1:
            fields["sales"] = net[0]
    basis["scope"] = "Consolidated"
    return basis, {
        k: dict(page=v["page"], values=v["values"], boxes=v["boxes"])
        for k, v in fields.items()
        if v
    }


def scan_text(raw, page):
    """Return local OCR leads only. These characters never populate financial inputs."""
    from credit_review.advanced.ocr import ocr

    words = ocr(raw, page, ROOT / ".local-models/ocr", 200)["words"]
    return "\n".join(decode.words(r) for r in decode.group(words))[:6000]


def inventory(doc):
    """Find an issuer suggestion and page references for manual covenant review."""
    names = []
    leads = []
    front = []
    for i in range(len(doc)):
        p = doc[i]
        width, height = p.get_size()
        if min(width, height) < 36 or max(width, height) > 1800 or width * height > 2600000:
            raise ValueError("Unsupported page size.")
        t = p.get_textpage()
        if t.count_chars() > 80000:
            raise ValueError("Page too dense.")
        text = " ".join(t.get_text_bounded().split())
        t.close()
        p.close()
        if i < 18:
            front.append(text[:700])
            names.extend(re.findall(r"\bPT\.?\s+[\w&.,' -]{2,85}?\s+Tbk\b", text[:480], re.I))
        hit = re.search(
            r"\bcovenants?\b|rasio (?:keuangan|lancar|utang|hutang)|current ratio|debt (?:service|to equity)|pembatasan pinjaman|financial ratios?",
            text,
            re.I,
        )
        if hit and len(leads) < 12:
            leads.append(dict(page=i + 1, excerpt=text[max(0, hit.start() - 90) : hit.end() + 155]))
    issuer = max(names, key=names.count) if names else ""
    return issuer, leads, " ".join(front)


def analyze(raw, agreement=False, benchmark=False):
    """Identify the document type before releasing any candidates for review."""
    start = perf_counter()
    digest = sha256(raw).hexdigest()
    with pdf.PdfDocument(raw) as doc:
        pages = len(doc)
        if not 1 <= pages <= 350:
            raise ValueError("Use a PDF of 1 to 350 pages.")
        issuer, leads, front = inventory(doc)
    out = dict(
        sha256=digest,
        pages=pages,
        issuer=issuer,
        leads=leads,
        basis=None,
        fields={},
        sparse=0,
        chosen={},
        kind="Agreement for manual review",
    )
    if not agreement:
        search = locate.discover(raw, digest)
        out.update(sparse=search["sparse"], chosen=search["chosen"])
        if sum(map(len, search["chosen"].values())) > 24:
            raise ValueError("Too many competing statements.")
        parsed = reader.tables(raw, search)
        basis, fields = candidates(search, parsed)
        if benchmark:
            out["baseline"] = candidates(search, parsed, False)[1]
        if basis and fields:
            out.update(basis=basis, fields=fields, kind="Annual statements")
        elif search["sparse"] == pages or len(front.strip()) < 60:
            out["kind"] = "Scan or image PDF"
        elif re.search(
            "laporan keuangan|financial statements|posisi keuangan|financial position", front, re.I
        ):
            out["kind"] = "Statement requiring manual review"
        else:
            out["kind"] = "Unrecognized document"
    if not front.strip() or out["kind"] == "Scan or image PDF":
        try:
            out["ocr_first"] = scan_text(raw, 1)
        except (ImportError, RuntimeError, OSError, ValueError):
            out["ocr_first"] = None
    out["ms"] = round(1000 * (perf_counter() - start))
    return out

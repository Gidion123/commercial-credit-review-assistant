"""Rebuild reading lanes, bound the lender and obligor, then verify the selected term."""

import re
from decimal import Decimal
from credit_review.scope.anchors import details, BANKS, check_bank
from credit_review.hybrid.pages import read_all
import pypdfium2 as pdf
from .lines import lines
from .tables import bands, box, grid, midpoint

SCREEN = re.compile(
    r"current ratio|debt (?:to )?(?:equity|service)|rasio lancar|DSCR|\bDER\b|interest coverage|rasio cakupan|debt[ -]to[ -]equity",
    re.I,
)
ALIASES = {
    "Company": r"perusahaan|the company|perseroan|entitas induk|company",
    "Grup": "group|grup",
    "Subsidiary": "entitas anak|the subsidiary|subsidiary",
}
LENDERS = {
    "BNI": "BNI|Negara Indonesia",
    "BCA": "BCA|Central Asia",
    "BRI": "BRI|Rakyat Indonesia",
    "BTN": "BTN|Tabungan Negara",
    "OCBC": "OCBC|NISP",
}


def match(pattern, text):
    """Match aliases at word boundaries to avoid partial lender names."""
    return re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.I)


def stream(cells):
    """Combine positioned text into rows in reading order."""
    rows = []
    for cell in sorted(cells, key=lambda c: c[1]):
        if not rows or cell[1] > rows[-1][0][1] + 4:
            rows.append([])
        rows[-1].append(cell)
    return [dict(bounds=box(group), text=" ".join(x[4] for x in sorted(group))) for group in rows]


def lanes(cells):
    """Keep bilingual columns and table blocks in separate reading streams."""
    blocks = bands(cells)
    if grid(cells):
        return {}
    main = [c for c in cells if 105 <= c[1] < 940]
    tables = [(b["type"]["label"][1] - 3, b["terms"]["bounds"][3] + 2) for b in blocks]
    body = [c for c in main if not any(a <= c[1] <= b for a, b in tables)]
    central = sum(c[0] < 425 and c[2] > 600 for c in body)
    parallel = sum(c[0] >= 510 and c[2] > 700 for c in body)
    if central >= 10 and parallel < 10:
        return {"full": stream(body)}
    result = {
        "left": stream([c for c in body if midpoint(c) < 510]),
        "right": stream([c for c in body if midpoint(c) >= 510]),
    }
    for k, rows in result.items():
        for band in blocks:
            for c in band["terms"]["cells"]:
                rows.append(dict(bounds=c[:4], text=c[4], table=True))
        rows.sort(key=lambda r: r["bounds"][1])
    return result


def clean(text):
    """Normalize broken abbreviations and quotation marks before matching."""
    text = re.sub(r'[”“"’]', "", text)
    text = re.sub(r"\( *(D[ES][RC]R?|CR|ICR) *\)", r"(\1)", text, flags=re.I)
    text = re.sub(r"\bdi *atas\b|\babove\b", "more than", text, flags=re.I)
    text = re.sub(r"\bat a (maximum|minimum)\b", r"\1", text, flags=re.I)
    text = re.sub(r"\bdebt-to-equity\b", "debt to equity", text, flags=re.I)
    text = re.sub(r"\brasio cakupan utang\b", "DSCR", text, flags=re.I)
    return text


def terms(rows, n):
    # Overlap only adjacent lines in the same language lane. Keep original coordinates.
    """Yield possible clauses with the original line coordinates."""
    for i, row in enumerate(rows):
        segment = [row]
        for x in rows[i + 1 : i + 4]:
            if x["bounds"][1] - segment[-1]["bounds"][3] > 19 or x.get("table") != row.get("table"):
                break
            segment.append(x)
        parts = [clean(t["text"]) for t in segment]
        text = " ".join(parts)
        for item in details(text, [], []):
            if item["pos"] >= len(parts[0]):
                continue
            end = item["pos"] + len(item["phrase"])
            stop = next(
                (a for a in range(1, len(parts) + 1) if len(" ".join(parts[:a])) >= end), len(parts)
            )
            region = segment[:stop]
            yield dict(
                metric=item["metric"],
                op=item["op"],
                value=item["value"],
                phrase=item["phrase"],
                text=" ".join(x["text"] for x in region),
                bounds=box([x["bounds"] for x in region]),
                row=i,
                page=n,
                table=bool(row.get("table")),
            )


def read_cells(path, meta):
    """Read likely clause pages together with their preceding context."""
    pages = read_all(path, meta)
    wanted = {k for i, t in enumerate(pages, 1) if SCREEN.search(t) for k in (i - 1, i) if k > 0}
    docmap = {}
    with pdf.PdfDocument(path) as doc:
        for n in sorted(wanted):
            page = doc[n - 1]
            cells = lines(page)
            page.close()
            docmap[n] = cells
    return docmap


def banknames(tasks):
    """Build the lender alias patterns for the current requests."""
    names = {k: re.escape(k) for k in BANKS}
    names.update(LENDERS)
    for q in tasks:
        if q["bank"]:
            names.setdefault(q["bank"], re.escape(q["bank"]))
    return names


def anchors(rows, tasks):
    """Locate borrower and bank headings in reading order."""
    people = {q["entity"]: ALIASES.get(q["entity"], re.escape(q["entity"])) for q in tasks}
    banks = banknames(tasks)
    result = []
    for i, r in enumerate(rows):
        s = r["text"]
        nearby = s + " " + (rows[i + 1]["text"] if i + 1 < len(rows) else "")
        entity = None
        for name, rx in people.items():
            m = match(rx, s)
            if not m or re.search(
                "jaminan|sebidang|registered|milik |guarantee|collateral|atas nama|afiliasi|pledged|owned by",
                s,
                re.I,
            ):
                continue
            if name != "Company" and s.isupper() and len(s) > 32:
                continue
            if name == "Company" and re.search(
                r"\b(?:dan|and) (?:entitas anak|subsidiaries)", s, re.I
            ):
                continue
            strong = bool(
                re.search(
                    r"(?:wajib|harus|diminta|require|shall|must|membatasi|restrict|memperoleh|lanjutan|continued|obtained|maintain|perjanjian|debitur)",
                    nearby,
                    re.I,
                )
                or len(s) < 25
                or re.search(r"\(" + rx + r"\)", s, re.I)
            )
            if strong or not entity:
                entity = (name, strong)
        found = []
        for name, rx in banks.items():
            m = match(rx, s)
            if m and (
                re.search(
                    r"bank|pinjaman|fasilitas|loan|facility|perjanjian|antara|agreement|dengan|from|and |kepada|dari |consent|credit",
                    s,
                    re.I,
                )
                or len(s) < 45
            ):
                found.append((m.start(), len(m[0]), name))
        result.append((entity, sorted(found), r))
    return result


def resolve(term, history, q):
    # Never inherit an entity across an intervening lender change unless explicitly repeated.
    """Resolve each term against the most recent applicable headings."""
    prior = history[: term["index"] + 1]
    bank = None
    person = None
    for ent, found, r in reversed(prior):
        if ent and not person and ent[1]:
            person = (ent[0], r)
        if found and not bank:
            last = max(z[0] for z in found)
            options = [z[2] for z in found if z[0] == last]
            lender = next((k for k in options if check_bank(q["bank"], k)), options[-1])
            bank = (lender, r)
        if bank and person:
            break
    if not person:
        return None
    if bank:
        # A fallback may not bridge an unrelated intervening bank heading.
        after = [
            r
            for _, _, r in prior
            if (r["page"], r["bounds"][1]) > (bank[1]["page"], bank[1]["bounds"][1])
        ]
        if any(
            re.match(r"^(?:PT[.]? )?Bank [A-Z]", r["text"])
            and not match(LENDERS.get(q["bank"], re.escape(q["bank"])), r["text"])
            for r in after
        ):
            return None
    if person[0] != q["entity"]:
        return None
    if q["bank"] and (not bank or not check_bank(q["bank"], bank[0])):
        return None
    if bank and bank[1]["page"] != term["page"]:
        if term["bounds"][1] > 565:
            return None
        if bank[1]["bounds"][1] < 290 and not re.search("Bank", bank[1]["text"], re.I):
            return None
    if person[1]["page"] != term["page"] and term["bounds"][1] > 365:
        return None
    if bank and bank[1]["page"] == term["page"] and person[1]["page"] != term["page"]:
        return None
    if (
        bank
        and q["bank"]
        and any(
            re.search("syndicat|sindikasi|club deal", r["text"], re.I) for _, _, r in prior[-18:]
        )
    ):
        return None
    return dict(
        **term,
        entity=person[0],
        lender=bank[0] if bank else "",
        subject=person[1],
        bank=bank[1] if bank else None,
    )


def trace(docmap, tasks):
    """Track lender and borrower context across page boundaries."""
    found = []
    for n, streams in docmap.items():
        for side, rows in streams.items():
            if not rows:
                continue
            previous = docmap.get(n - 1, {}).get(side, [])
            prior = [dict(**r, page=n - 1) for r in previous] + [dict(**r, page=n) for r in rows]
            markings = anchors(prior, tasks)
            for item in terms(rows, n):
                item.update(index=len(previous) + item["row"], lane=side)
                found.append((item, markings))
    return found


def assess(choices, q):
    """Assess whether the request can be resolved from the candidate terms."""
    group = [r for r in choices if r["metric"] == q["metric"]]
    if not group:
        return "missing", None
    if len({(x["op"], Decimal(x["value"])) for x in group}) != 1:
        return "conflict", None
    references = {x["agreement"]["reference"] for x in group if x.get("agreement")}
    if len(references) > 1 or len({x["page"] for x in group}) > 1:
        return "multiple facilities", None
    return "candidate", group[0]


def evaluate(choices, q, ask):
    """Check the chosen term against its scope before reporting a match."""
    status, term = assess(choices, q)
    slots = []
    seen = set()
    if term:
        for r in choices:
            if r["page"] != term["page"]:
                continue
            key = r["metric"], r["op"], Decimal(r["value"])
            if key not in seen:
                slots.append(r)
                seen.add(key)
    raw = ""
    ms = 0
    if len(slots) > 9:
        status = "multiple facilities"
    elif slots:
        raw, ms = ask(slots, q)
        if (
            raw not in list("123456789")
            or not 1 <= int(raw) <= len(slots)
            or slots[int(raw) - 1]["metric"] != q["metric"]
        ):
            status = "reader mismatch"
    return dict(
        status=status,
        raw=raw,
        ms=ms,
        choices=len(slots),
        proposal=term if status == "candidate" else None,
    )

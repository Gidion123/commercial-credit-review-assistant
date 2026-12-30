"""Detect local scope evidence before selecting a numeric phrase. No answer keys."""

from decimal import Decimal
import re
from credit_review.hybrid.guard import ALIASES, DIRECTIONS

NAMES = {
    **ALIASES,
    "DSCR": r"DSCR|debt service cover(?:age)?(?: ratio)?",
    "DER": r"DER|debt (?:to )?equity(?: ratio)?|rasio utang terhadap (?:ekuitas|modal)",
    "ICR": r"interest cover(?:age)? ratio|ICR",
    "CR": r"current ratio|rasio (?:keuangan )?lancar",
    "Debt/EBITDA": r"(?:total )?debt (?:to |/ ?)(?:adjusted )?ebitda(?: ratio)?",
}
OPS = {
    **DIRECTIONS,
    "tidak kurang dari": ">=",
    "no less than": ">=",
    "lebih besar dari": ">",
    "bigger than": ">",
    "greater than": ">",
    "at a minimum of": ">=",
    "minimum sebesar": ">=",
    "minimum of": ">=",
    "maximum of": "<=",
    "at least": ">=",
    "not less than": ">=",
    "not exceeding": "<=",
    "does not exceed": "<=",
    "tidak melebihi": "<=",
    "paling sedikit": ">=",
    "paling tinggi": "<=",
    "sekurang-kurangnya": ">=",
    "no more than": "<=",
    "at most": "<=",
    "maksimal sebesar": "<=",
    ">=": ">=",
    "<=": "<=",
    "≥": ">=",
    "≤": "<=",
    ">": ">",
    "<": "<",
}


def union(values):
    """Escape aliases and match longer names before their prefixes."""
    return "|".join(re.escape(k) for k in sorted(values, key=len, reverse=True))


D = union(OPS)
LABEL = "|".join(NAMES.values())
RX = re.compile(
    rf"(?<!adjusted )(?<!net )(?<!bearing )(?<!consolidated )(?<!adj )(?<!\w)(?:({D}) +)?({LABEL})\b(?: *\((?:cr|dscr|der|icr)\))?\)? *(?:[:,=-] *)?(?:(?:of|at|is|of at|at the|must be|shall be|sebesar|adalah) +)?(?:({D}) *)?(?:(?:of|sebesar|dari) +)?(\d{{1,3}}(?:[.,]\d{{1,4}})?|one|satu|two|dua|three|tiga|four|empat|five|lima)(?![\d.,]\d) *(%|times?\b|kali\b|x\b|: *1\b)?",
    re.I,
)
PARENT = r"(?:the )?company|perusahaan|entitas induk|perseroan|parent entity"
BANKS = [
    "Mandiri",
    "BCA",
    "Central Asia",
    "BNI",
    "BRI",
    "CIMB",
    "Permata",
    "OCBC",
    "NISP",
    "Danamon",
    "Maybank",
    "IIF",
    "SMI",
    "DBS",
    "BTPN",
    "MUFG",
    "UOB",
    "HSBC",
    "Panin",
    "BJB",
    "BCA Syariah",
]


def marks(text, names, parent=False):
    """Locate issuer aliases while distinguishing a parent reference."""
    opts = {re.escape(a): a for a in names if a and not (parent and a == "Company")}
    if parent:
        opts[PARENT] = "Company"
    hits = []
    for regex, name in opts.items():
        for m in re.finditer(rf"(?<!\w)(?:{regex})(?!\w)", text, re.I):
            near = text[m.end() : m.end() + 70]
            strong = bool(
                re.match(
                    r" *[,:(\-]? *(?:continued|lanjutan|wajib|diwajibkan|harus|juga harus|must|shall|requires|is required|has to|to maintain|sebagai|berkewajiban|agrees to maintain|diharuskan|dan entitas|memiliki kewajiban|sebagai debitur)",
                    near,
                    re.I,
                )
            )
            hits.append((m.start(), m.end(), name, strong))
    return sorted(hits)


def details(text, entities, banks):
    """Collect borrower and lender mentions in a disclosure."""
    people = marks(text, entities, True)
    lenders = marks(text, banks)
    result = []
    for m in RX.finditer(text):
        left, label, right, num, unit = m.groups()
        if bool(left) == bool(right):
            continue
        metric = next((k for k, p in NAMES.items() if re.fullmatch(p, label, re.I)), None)
        if not metric:
            continue
        num = dict(
            one="1",
            satu="1",
            two="2",
            dua="2",
            three="3",
            tiga="3",
            four="4",
            empat="4",
            five="5",
            lima="5",
        ).get(num.lower(), num)
        value = Decimal(num.replace(",", ".")) / (100 if unit == "%" else 1)
        prior = [a for a in people if a[1] <= m.start() and m.start() - a[1] <= 5000]
        strong = [a for a in prior if a[3]]
        anchor = (strong or prior or [None])[-1]
        if anchor and not strong and m.start() - anchor[1] > 1100:
            anchor = None
        lender = next(
            (a for a in reversed(lenders) if a[1] <= m.start() and m.start() - a[1] <= 5000), None
        )
        result.append(
            dict(
                metric=metric,
                phrase=m[0].strip(),
                op=OPS[(left or right).lower()],
                value=str(value),
                pos=m.start(),
                entity=anchor[2] if anchor else "",
                anchor=anchor[0] if anchor else None,
                strong=bool(anchor and anchor[3]),
                lender=lender[2] if lender else "",
                bank_pos=lender[0] if lender else None,
            )
        )
    return result


def inventory(pages, tasks):
    """Index page-level candidates for all requested credit terms."""
    entities = sorted({q["entity"] for q in tasks})
    banks = sorted(set(BANKS) | {q["bank"] for q in tasks if q["bank"]})
    rows = []
    for n, text in enumerate(pages, 1):
        if not text:
            continue
        for r in details(text, entities, banks):
            r.update(page=n, bank_page=n)
            if not r["lender"] and r["pos"] < 900 and n > 1 and r["entity"]:
                prev = pages[n - 2]
                lenders = marks(prev, banks)
                names = marks(prev, entities, True)
                if (
                    lenders
                    and names
                    and names[-1][2] == r["entity"]
                    and len(prev) - lenders[-1][1] < 950
                ):
                    r.update(lender=lenders[-1][2], bank_pos=lenders[-1][0], bank_page=n - 1)
            if n > 1 and not r["entity"] and r["pos"] < 760 and not r["lender"]:
                prev = pages[n - 2]
                names = marks(prev, entities, True)
                lenders = marks(prev, banks)
                repeats = marks(text[r["pos"] : r["pos"] + 380], entities, True)
                if (
                    names
                    and lenders
                    and repeats
                    and names[-1][2] == repeats[0][2]
                    and len(prev) - names[-1][1] < 600
                ):
                    r.update(
                        entity=names[-1][2],
                        anchor=r["pos"] + repeats[0][0],
                        lender=lenders[-1][2],
                        bank_pos=lenders[-1][0],
                        bank_page=n - 1,
                    )
            if n > 1 and r["entity"] == "Company" and r["lender"] and not r["strong"]:
                prev_names = marks(pages[n - 2], entities, True)
                if prev_names and prev_names[-1][2] != "Company" and prev_names[-1][2] not in text:
                    r["entity"] = ""
            rows.append(r)
    return rows


def check_bank(request, actual):
    """Check whether the detected lender satisfies the requested bank scope."""
    if not request:
        return True
    return actual == request or {request, actual} in (
        {"OCBC", "NISP"},
        {"BCA", "Central Asia"},
        {"BNI", "Negara Indonesia"},
        {"BRI", "Rakyat Indonesia"},
        {"BTN", "Tabungan Negara"},
    )


def select(rows, q):
    """Choose a term only when its entity and lender match."""
    pool = [
        r
        for r in rows
        if r["metric"] == q["metric"]
        and r["entity"] == q["entity"]
        and check_bank(q["bank"], r["lender"])
    ]
    if not pool:
        return "no scope evidence", None
    if len({(r["op"], Decimal(r["value"])) for r in pool}) != 1:
        return "competing limits", None
    best = max(
        pool, key=lambda r: (r["strong"], bool(re.search("ratio|DSCR|DER", r["phrase"], re.I)))
    )
    return "provisional", best


def snippets(pages, r):
    """Return nearby text for the analyst to verify the selection."""

    def clip(page, start, before, after):
        """Limit the excerpt to the relevant source span."""
        if start is None:
            return ""
        return pages[page - 1][max(0, start - before) : start + after]

    return dict(
        subject=clip(r["page"], r["anchor"], 28, 95),
        bank=clip(r["bank_page"], r["bank_pos"], 30, 48),
        clause=clip(r["page"], r["pos"], 48, 130),
    )

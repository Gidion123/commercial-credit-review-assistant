"""Paired financial statement rows in the printed scale. Uncertain rows stay unresolved."""

import re
from decimal import Decimal
from credit_review.layout.tables import box, midpoint

FIELDS = {
    "CA": "Current assets",
    "TA": "Total assets",
    "CL": "Current liabilities",
    "TL": "Total liabilities",
    "EQ": "Total equity",
    "GP": "Gross profit",
}
LABELS = {
    "CA": r"(?:jumlah|total) (?:aset|aktiva) lancar|total current assets",
    "TA": r"(?:jumlah|total) (?:aset|aktiva)|total assets",
    "CL": r"(?:jumlah|total) (?:liabilitas|kewajiban) (?:lancar|jangka pendek)|total (?:current|short term) liabilities",
    "TL": r"(?:jumlah|total) (?:liabilitas|kewajiban)|total liabilities",
    "EQ": r"(?:jumlah|total) ekuitas|total equity",
    "GP": r"laba (?:kotor|bruto)|gross profit",
}


def amount(raw):
    """Parse a printed amount while retaining its accounting sign."""
    s = raw.strip()
    if not re.fullmatch(
        r"(?:\d{1,3}(?:\.\d{3})+(?:,\d{2})?|\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d{1,3}(?: \d{3})+|\d{4,})",
        s,
    ):
        return
    frac = bool(re.search(r"[.,]\d{2}$", s))
    integer = re.sub(r"\D", "", s[:-3] if frac else s)
    if len(integer) < 4:
        return
    return integer + ("." + s[-2:] if frac else "")


def center(c):
    """Return the vertical midpoint of the word box."""
    return (c[1] + c[3]) / 2


def identify(row):
    """Determine the financial row from labels on either side of its values."""
    labels = []
    for side in (0, 1):
        tokens = [
            v[4]
            for v in row
            if (midpoint(v) < 420 if not side else v[0] > 650) and re.search("[a-zA-Z]", v[4])
        ]
        text = re.sub("[^a-z]+", " ", " ".join(tokens).lower()).strip()
        if re.fullmatch(r"(?:[a-z] )+[a-z]", text):
            text = text.replace(" ", "").replace("total", "total ", 1)
        for k, pattern in LABELS.items():
            if re.fullmatch(pattern, text) and not (side and k == "TL"):
                labels.append(k)
    if len(set(labels)) == 1:
        return labels[0]


def rectangles(regions, kind):
    """Keep high-confidence regions of the requested layout type."""
    return [x["bounds"] for x in regions if x["kind"] == kind and x["score"] >= 0.50]


def read_page(obs, source, vision=False):
    """Pair amount columns with labels from one text or image source."""
    cells = obs["native"] if source == "native" else obs[source]["words"]
    columns = rectangles(obs["regions"], "table column") if vision else []
    rows = rectangles(obs["regions"], "table row") if vision else []
    lines = []
    for word in sorted(cells, key=center):
        if word[3] - word[1] < 3:
            continue
        if not lines or center(word) - center(lines[-1][0]) > 5:
            lines.append([])
        lines[-1].append(word)
    results = {}
    for j, line in enumerate(lines):
        row = sorted(line)
        field = identify(row)
        before = lines[j - 1] if j and center(row[0]) - center(lines[j - 1][0]) < 19 else []
        after = (
            lines[j + 1]
            if j + 1 < len(lines) and center(lines[j + 1][0]) - center(row[0]) < 19
            else []
        )

        def words(group):
            """Normalize the label text within a detected row."""
            return " ".join(v[4] for v in sorted(group)).lower().strip()

        if field in ("TL", "TA", "EQ") and re.search(
            r"jangka panjang|attributable to|yang dapat|tidak lancar|non.current", words(after)
        ):
            continue
        if field == "TL" and "jangka pendek" in words(after):
            field = "CL"
        if (
            not field
            and re.search(r"total liabilitas jangka", words(before))
            and re.search(r"\bpendek\b", words(row))
        ):
            field = "CL"
        if not field:
            continue
        nums = [v for v in row if v[0] >= 300 and amount(v[4]) is not None]
        if len(nums) != 2 or nums[0][2] >= nums[1][0]:
            continue
        if any(
            v[4].strip() in ("-", "(", "−", ")") and min(abs(v[2] - x[0]) for x in nums) < 9
            for v in row
        ):
            continue
        evidence = []
        if vision:
            found = []
            for v in nums:
                hits = [
                    b
                    for b in columns
                    if b[0] <= midpoint(v) <= b[2] and b[1] - 5 <= center(v) <= b[3] + 5
                ]
                if len(hits) != 1:
                    break
                found.append(hits[0])
            if len(found) != 2 or midpoint(found[0]) >= midpoint(found[1]):
                continue
            spans = [b for b in rows if all(b[1] - 2 <= center(v) <= b[3] + 2 for v in nums)]
            if not spans:
                continue
            evidence = [*found, min(spans, key=lambda b: abs(center(b) - center(nums[0])))]
        item = dict(
            values=[amount(v[4]) for v in nums],
            raw=[v[4] for v in nums],
            boxes=[v[:4] for v in nums],
            bounds=box(row),
            regions=evidence,
            method=source + (" + TATR" if vision else ""),
        )
        results.setdefault(field, []).append(item)
    return {k: items[0] for k, items in results.items() if len(items) == 1}


def same(x, y):
    """Compare both periods numerically despite formatting differences."""
    return all(Decimal(a) == Decimal(b) for a, b in zip(x["values"], y["values"], strict=True))


def choose(obs):
    """Select a reading based on source availability and agreement."""
    if not obs["native"]:
        return obs.get("rescan", {})
    native = read_page(obs, "native")
    pixels = read_page(obs, "second", True)
    merged = {}
    for k in sorted(set(native) | set(pixels)):
        x, y = native.get(k), pixels.get(k)
        if x and y and not same(x, y):
            continue
        merged[k] = dict(y or x, agreement=bool(x and y))
    return merged


def reconcile(pages):
    """Check statement totals across pages and keep unresolved values visible."""
    totals = {}
    for page, rows in pages.items():
        for k, v in rows.items():
            totals.setdefault(k, []).append(v)
    if any(len(totals.get(k, [])) != 1 for k in ("TA", "TL", "EQ")):
        return "incomplete"
    for i in (0, 1):
        a, b, c = [Decimal(totals[k][0]["values"][i]) for k in ("TA", "TL", "EQ")]
        if a != b + c:
            return "mismatch"
    return "balanced"

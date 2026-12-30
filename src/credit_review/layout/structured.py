"""Specialize by header geometry, without issuer names, known pages or reference values."""

import re
from .identity import agreement
from .tables import box, midpoint
from .reader import resolve, match, banknames, clean, details, ALIASES, read_cells, lanes, trace


def evidence(n, c):
    """Keep page, text and bounding box together for citation."""
    return dict(page=n, text=c[4], bounds=c[:4])


def aligned(cells, y):
    """Collect cells at the same vertical position within the alignment tolerance."""
    return sorted(c for c in cells if abs(c[1] - y) <= 3)


def make_items(n, subject, bank, group, year=None):
    """Build covenant candidates for one owner and lender group."""
    text = " ".join(c[4] for c in group)
    for m in details(clean(text), [], []):
        yield dict(
            metric=m["metric"],
            phrase=m["phrase"],
            op=m["op"],
            value=m["value"],
            text=text,
            page=n,
            bounds=box(group),
            subject=subject,
            bank=bank,
            year=year,
            lane="grid",
            table=True,
        )


def merged(cells, n):
    """Recover rows under a shared heading spanning multiple columns."""
    for h in cells:
        if h[4].lower() != "lenders":
            continue
        row = aligned(cells, h[1])
        e = next((v for v in row if v[4].lower() == "entity"), None)
        t = next((v for v in row if "ratio covenant" in v[4].lower()), None)
        if not e or not t or not midpoint(h) < midpoint(e) < midpoint(t):
            continue
        a, b = midpoint(h) + 40, midpoint(e) + 55
        bank = subject = None
        items = []
        for c in sorted(cells, key=lambda v: v[1]):
            if not h[1] < c[1] < 930 or c[0] < b or not re.search(r"[a-zA-Z]", c[4]):
                continue
            row = aligned(cells, c[1])
            lender = next(
                (v for v in row if v[0] < a and re.search(r"bank|^PT ", v[4], re.I)), None
            )
            if lender:
                bank = evidence(n, lender)
                subject = None
            holder = next(
                (
                    v
                    for v in row
                    if a <= v[0] < b and re.match(r"(?:[A-Z]{2,}\b|Perusahaan|The Company)", v[4])
                ),
                None,
            )
            if holder:
                subject = evidence(n, holder)
            if subject and bank and c[1] - subject["bounds"][1] < 110:
                items.extend(make_items(n, subject, bank, [c]))
        return items


def annual(cells, n, prior):
    # Require two aligned years, an explicit entity heading and an inequality in the same column.
    """Read a year-specific term only when the header and inequality align."""
    headers = [v for v in cells if re.fullmatch(r"20\d\d", v[4]) and 320 < midpoint(v) < 690]
    if not headers:
        return
    items = []
    recognized = False
    for h in headers:
        years = aligned(headers, h[1])
        if len(years) != 2 or h != max(years, key=lambda v: v[4]) or years[0][4] == years[1][4]:
            continue
        stop = min([v[1] for v in headers if v[1] > h[1] + 4] + [930])
        subject = None
        for c in cells:
            if not h[1] < c[1] < stop or c[0] > 240:
                continue
            if c[4] in ("Entitas", "Entitas Anak", "Perusahaan"):
                subject = evidence(n, c)
            if not subject:
                continue
            row = aligned(cells, c[1])
            vals = [
                v
                for v in row
                if re.match(r"[≥≤<>]", v[4])
                and min(years, key=lambda z: abs(midpoint(z) - midpoint(v))) == h
                and abs(midpoint(v) - midpoint(h)) < 55
            ]
            if len(vals) != 1:
                continue
            recognized = True
            history = [(n - 1, v) for v in prior if v[1] > 500] + [
                (n, v) for v in cells if v[1] < c[1]
            ]
            bank = next(
                (
                    evidence(p, v)
                    for p, v in reversed(history)
                    if v[0] < 510 and re.search(r"\bPT Bank\b", v[4], re.I)
                ),
                None,
            )
            if bank and (bank["page"] == n or c[1] < 500):
                items.extend(make_items(n, subject, bank, [c, vals[0]], evidence(n, h)))
    if recognized:
        return items


def extract(path, meta, tasks):
    """Index both prose and structured table terms in a single filing."""
    pages = read_cells(path, meta)
    grids, streams = {}, {}
    for n, cells in pages.items():
        prior = pages.get(n - 1, [])
        items = merged(cells, n)
        if items is None:
            items = collateral(cells, n, prior)
        if items is None:
            items = annual(cells, n, prior)
        if items is None:
            streams[n] = lanes(cells)
        else:
            grids[n] = items
    return trace(streams, tasks), grids


def scoped(term, history, q):
    # An explicit subsidiary section governs local generic references to "the Company".
    """Resolve generic company references within their local borrower section."""
    rows = history[: term["index"] + 1]
    for i in range(len(rows) - 1, -1, -1):
        _, _, r = rows[i]
        if r["page"] != term["page"]:
            break
        if re.fullmatch(r"(?:The Company|Perusahaan)(?: \(.+\))?", r["text"], re.I):
            break
        m = re.match(r"^PT .*?\(([A-Z]{2,10})\)\s*[-–]\s*(?:Entitas Anak|Subsidiary)", r["text"])
        if m:
            if m[1] != q["entity"]:
                return
            revised = rows.copy()
            revised[i] = ((m[1], True), rows[i][1], r)
            for j in range(i + 1, len(rows)):
                entity, banks, line = rows[j]
                if entity and entity[0] == "Company":
                    revised[j] = (None, banks, line)
            return resolve(term, revised, q)
    return resolve(term, history, q)


def choices_for(index, q):
    """Combine eligible table and prose choices for the requested facility."""
    found, grids = index
    items = []
    for term, history in found:
        resolved = scoped(term, history, q)
        if resolved:
            resolved["agreement"] = agreement(resolved, history)
            items.append(resolved)
    for group in grids.values():
        for t in group:
            if t.get("owner") and t["owner"] != q["entity"]:
                continue
            if "ambiguous" in t:
                if q["bank"] and match(banknames([q])[q["bank"]], t["ambiguous"]):
                    return []
                continue
            if not q["bank"] or not match(banknames([q])[q["bank"]], t["bank"]["text"]):
                continue
            name = t["subject"]["text"]
            if t.get("year"):
                if name != q["entity"]:
                    continue
            elif not match(ALIASES.get(q["entity"], re.escape(q["entity"])), name):
                continue
            items.append(dict(**t, entity=q["entity"], lender=q["bank"]))
    return items


def owner(c):
    """Identify a company heading from its printed cell text."""
    if re.fullmatch(r"Perusahaan/ *The Company", c[4], re.I):
        return "Company"
    m = re.fullmatch(r"Entitas Anak/ *Subsidiary *[-–] *([A-Z0-9]+)", c[4])
    if m:
        return m[1]


def title(cells, title):
    """Find the original cell containing an exact heading."""
    return next((c for c in cells if c[4].lower() == title.lower()), None)


def related(prior, n, entity, bank):
    # A matching prior row is an inspection lead only. Never infer contractual identity.
    """Find earlier context for inspection without assigning agreement identity."""
    head = title(prior, "Facility Type")
    creditor = title(prior, "Creditor")
    if not head or not creditor or abs(head[1] - creditor[1]) > 3:
        return
    markers = [
        v
        for v in prior
        if v[1] > head[1]
        and v[0] < midpoint(creditor) + 16
        and (owner(v) or v[4].startswith("PT "))
    ]
    scope = None
    links = []
    for i, c in enumerate(markers):
        if owner(c):
            scope = owner(c)
            continue
        if scope != entity or bank.casefold() != c[4].casefold():
            continue
        end = markers[i + 1][1] - 2 if i + 1 < len(markers) else min(c[1] + 45, 930)
        kinds = [
            v
            for v in prior
            if c[1] - 2 <= v[1] < end
            and abs(midpoint(v) - midpoint(head)) < 34
            and v[0] > midpoint(creditor) + 25
        ]
        if (
            not kinds
            or abs(kinds[0][1] - c[1]) > 2
            or sum(bool(re.match("Kredit|Pinjaman", v[4])) for v in kinds) != 1
        ):
            return
        links.append(dict(page=n - 1, text=" ".join(v[4] for v in kinds), bounds=box([c] + kinds)))
    if len(links) == 1:
        return links[0]


def collateral(cells, n, prior):
    """Read collateral evidence in the context of the preceding facility."""
    heads = [title(cells, k) for k in ("Creditor", "Collateral", "Financial Ratio")]
    if not all(heads) or max(c[1] for c in heads) - min(c[1] for c in heads) > 4:
        return
    left, center, right = map(midpoint, heads)
    if not left < center < right:
        return
    starts = [
        c
        for c in cells
        if c[1] > heads[0][1] and c[0] < left + 16 and (owner(c) or c[4].startswith("PT "))
    ]
    subject = None
    items = []
    for i, c in enumerate(starts):
        if owner(c):
            subject = c
            continue
        if not subject:
            continue
        stop = starts[i + 1][1] - 2 if i + 1 < len(starts) else min(934, c[1] + 120)
        values = [
            v
            for v in cells
            if c[1] - 2 <= v[1] < stop
            and v[0] > (center + right) / 2
            and abs(midpoint(v) - right) < 85
        ]
        # Multiple creditors aligned with a single block must not be read as bilateral.
        stacked = (
            i + 1 < len(starts) and not owner(starts[i + 1]) and starts[i + 1][1] - c[1] <= 10
        ) or (i > 0 and not owner(starts[i - 1]) and c[1] - starts[i - 1][1] <= 10)
        if stacked:
            items.append(dict(ambiguous=c[4], owner=owner(subject)))
            continue
        for label, value in zip(values, values[1:]):
            if not 2 < value[1] - label[1] < 15 or not re.match(
                r"(?:maksimal|minimal|maximum|minimum|[≤≥])", value[4], re.I
            ):
                continue
            if re.search("security|adjusted|leverage", label[4], re.I):
                continue
            for item in make_items(n, evidence(n, subject), evidence(n, c), [label, value]):
                item.update(related=related(prior, n, owner(subject), c[4]), owner=owner(subject))
                items.append(item)
    return items

"""Header-relative column assignment for subsidiary grids and bilingual key/value bands."""

import re


def midpoint(c):
    """Locate the cell midpoint used for grouping."""
    return (c[0] + c[2]) / 2


def box(group):
    """Find the smallest bounding rectangle enclosing a group."""
    return [
        min(c[0] for c in group),
        min(c[1] for c in group),
        max(c[2] for c in group),
        max(c[3] for c in group),
    ]


def bands(cells):
    """Partition the page into horizontal bands."""
    labels = {
        "jenis pinjaman": "type",
        "plafon": "limit",
        "tingkat bunga": "rate",
        "jatuh tempo": "maturity",
        "tujuan penggunaan": "purpose",
        "jaminan": "security",
        "pembatasan rasio keuangan": "terms",
    }
    keys = [c for c in cells if c[0] < 300 and c[4].lower() in labels]
    output = []
    for k, c in enumerate(keys):
        name = labels[c[4].lower()]
        if name == "type":
            output.append({})
        if not output:
            continue
        stop = keys[k + 1][1] - 3 if k + 1 < len(keys) else c[1] + 68
        group = [
            v for v in cells if c[1] - 3 <= v[1] < stop and 330 < midpoint(v) < 735 and v[0] > 265
        ]
        if not group:
            continue
        output[-1][name] = dict(
            text=" ".join(v[4] for v in group), bounds=box(group), label=c[:4], cells=group
        )
    return [o for o in output if "terms" in o and "type" in o]


def grid(cells):
    """Detect a table layout from repeated cell alignments."""
    heads = {}
    for c in cells:
        if c[1] > 420:
            continue
        for k, rx in [
            ("DSCR", r"^\(DSCR\)$"),
            ("DER", r"^\(DER\)$"),
            ("maturity", "^Maturity Date"),
            ("type", "^Facility Type"),
            ("creditor", "^Creditor$"),
        ]:
            if re.search(rx, c[4], re.I):
                heads.setdefault(k, c)
    if set(heads) != {"DSCR", "DER", "maturity", "type", "creditor"}:
        return []
    if max(c[1] for c in heads.values()) - min(c[1] for c in heads.values()) > 38:
        return []
    start = max(c[1] for c in heads.values())
    groups = [c for c in cells if c[1] > start and re.search(r"Subsidiaries *- *PT ", c[4], re.I)]
    results = []
    for j, g in enumerate(groups):
        stop = groups[j + 1][1] - 2 if j + 1 < len(groups) else 919
        block = [c for c in cells if g[1] + 2 < c[1] < stop]
        dates = [
            c
            for c in block
            if abs(midpoint(c) - midpoint(heads["maturity"])) < 40
            and re.match(r"\d{1,2} [A-Za-z]+ 20\d\d", c[4])
        ]
        terms = {}
        for k in ["DSCR", "DER"]:
            matches = [c for c in block if abs(midpoint(c) - midpoint(heads[k])) < 34]
            if matches:
                terms[k] = dict(
                    text=" ".join(c[4] for c in matches), bounds=box(matches), label=heads[k][:4]
                )
        creditor = [
            c
            for c in block
            if c[0] < midpoint(heads["type"]) - 49 and c[2] < midpoint(heads["type"]) + 35
        ]
        name = re.split(r"Subsidiaries *- *", g[4], flags=re.I)[-1]
        multi = len(dates) != 1
        results.append(
            dict(
                name=name,
                heading=g[:4],
                bounds=box([g] + block),
                creditors=" ".join(c[4] for c in creditor),
                maturity=None if multi else dates[0][4].strip().rstrip("/").strip(),
                date_box=None if multi else dates[0][:4],
                terms={} if multi else terms,
                status="manual split" if multi else "row",
            )
        )
    return results

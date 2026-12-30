"""Reconcile reported repricing exposure to a separate carrying-value column."""

from .decode import group, boxes, note_scale, words, label, number, mid, record


def tie_out(report, details, balances):
    """Check reported rate components against a separate carrying amount."""
    if not all(k in details for k in ("floating", "fixed")):
        return None
    if set(balances) != {"note_short", "note_long", "note_bonds", "note_leases"}:
        return None
    f = report["fields"]
    if not all(k in f for k in ("short", "lease_cur", "lease_long")):
        return None
    b = {k: r["value"] for k, r in balances.items()}
    total = sum(b.values())
    rates = details["floating"]["value"] + details["fixed"]["value"]
    if (
        total != rates
        or b["note_short"] != f["short"]["value"]
        or b["note_leases"] != f["lease_cur"]["value"] + f["lease_long"]["value"]
    ):
        return None
    return dict(total=total, bank=b["note_short"] + b["note_long"], evidence=balances)


def bridge(raw, report, details):
    """Reconcile rate exposure with its note before reporting a split."""
    if "floating" not in details or "fixed" not in details:
        return None
    fields = report["fields"]
    pages = {fields[k]["page"] for k in ("due_short", "due_long", "due_lease") if k in fields}
    if len(pages) != 1:
        return None
    n = pages.pop()
    rows = group(boxes(raw, n, None, "native"))
    if note_scale(rows) != report.get("scale"):
        return None
    index = next((i for i, r in enumerate(rows) if "2026 2027 2028 2029" in words(r)), None)
    if not index or words(rows[index + 1]) != "2025":
        return None
    header = next((c for c in rows[index - 1] if "nilai buku" in c[4].lower()), None)
    if not header:
        return None
    result = {}
    for r in rows[index + 2 :]:
        if "2024" in words(r):
            break
        key = {
            "utang bank jangka pendek": "note_short",
            "utang bank jangka panjang": "note_long",
            "obligasi": "note_bonds",
            "liabilitas sewa": "note_leases",
        }.get(label(r))
        if not key:
            continue
        values = [c for c in r if c[0] > 360 and number(c[4]) is not None]
        if (
            key in result
            or len(values) < 3
            or number(values[0][4]) < 0
            or abs(mid(values[0]) - mid(header)) > 45
        ):
            return None
        if number(values[1][4]) >= 0 or sum(number(c[4]) for c in values[2:]) != number(
            values[1][4]
        ):
            return None
        result[key] = record(n, label(r), values[0], [header[:4], rows[index + 1][0][:4]])
    return tie_out(report, details, result)

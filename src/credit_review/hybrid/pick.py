"""Limit model choices to phrases present in the source passage."""

from .pages import excerpt
from .guard import DIRECTIONS, ALIASES
import re
from decimal import Decimal


def candidates(context):
    """Enumerate candidate phrases inside the retrieved context."""
    labels = "|".join(ALIASES.values())
    direction = "|".join(DIRECTIONS)
    pattern = (
        rf"\b(?:({direction}) )?({labels})\b"
        rf"(?: \((?:cr|dscr|der|icr)\))? (?:at (?:the )?)?(?:of )?(?:({direction}) *)?"
        r"(?:(?:of|sebesar) )?(\d+(?:[.,]\d+)?) *(times|x|kali|%)"
    )
    rows = []
    for m in re.finditer(pattern, context, re.I):
        a, label, b, num, unit = m.groups()
        if bool(a) == bool(b):
            continue
        value = Decimal(num.replace(",", ".")) / (100 if unit == "%" else 1)
        rows.append(
            dict(phrase=m[0], label=label, op=DIRECTIONS[(a or b).lower()], value=str(value))
        )
    return rows[:9]


def validate_pick(context, metric, raw):
    """Require the proposed choice to match an available phrase and metric."""
    opts = candidates(context)
    if raw.strip() == "0":
        return "abstained", None
    if raw.strip() not in [str(i + 1) for i in range(len(opts))]:
        return "invalid", None
    row = opts[int(raw) - 1]
    relevant = [x for x in opts if re.fullmatch(ALIASES[metric], x["label"], re.I)]
    if row not in relevant or len({(x["op"], Decimal(x["value"])) for x in relevant}) != 1:
        return "unconfirmed", None
    return "candidate", row


def alternatives(pages, rows, top, metric):
    """Collect competing readings for inspection across the leading pages."""
    terms = {}
    for h in top[:3]:
        for row in candidates(excerpt(pages, rows[h["index"]])):
            if re.fullmatch(ALIASES.get(metric, "(?!)"), row["label"], re.I):
                key = (h["page"], row["op"], Decimal(row["value"]))
                terms.setdefault(key, row["phrase"])
    return terms

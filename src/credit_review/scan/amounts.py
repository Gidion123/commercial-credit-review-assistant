"""Strict Indonesian amount parsing and pair-level consensus."""

import re
from decimal import Decimal


def amount(text):
    """Interpret a single financial amount without losing its sign."""
    s = text.strip()
    if s in {"-", "–", "—"}:
        return "dash"
    if not re.fullmatch(
        r"(?:-?|\()(?:(?:[1-9][0-9]{0,2}(?:\.[0-9]{3})+)|0|[1-9][0-9]*)(?:,[0-9]{1,2})?\)?", s
    ):
        return None
    if s.startswith("(") != s.endswith(")"):
        return None
    value = Decimal(s.strip("()").replace(".", "").replace(",", "."))
    if s.startswith("("):
        value = -value
    return format(value, "f").rstrip("0").rstrip(".") if "." in str(value) else str(value)


def parts(raw):
    """Separate the proposed fields before numeric validation."""
    tokens = raw.split("|")
    return tokens if len(tokens) == 2 else ["", ""]


def parse(raw):
    """Decode the model response and reject invalid financial cells."""
    return tuple(amount(x) for x in parts(raw))


def agree(records, minimum=3):
    """Require enough independent readings to agree on a value."""
    readings = [parse(row["raw"]) for row in records]
    if len(records) != 3 or len({row["reader"] for row in records}) != 3:
        raise ValueError("Expected three readers")
    for pair in readings:
        if None not in pair and readings.count(pair) >= minimum:
            return pair
    return (None, None)

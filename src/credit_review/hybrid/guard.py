"""Check proposed covenant readings against the retrieved passage."""

import json
import re
from decimal import Decimal

DIRECTIONS = {
    "minimum": ">=",
    "minimal": ">=",
    "maksimum": "<=",
    "maksimal": "<=",
    "maximum": "<=",
    "lebih dari": ">",
    "more than": ">",
    "kurang dari": "<",
    "less than": "<",
}
ALIASES = {
    "DSCR": r"DSCR|debt service cover(?:age)? ratio",
    "DSR": r"debt service ratio",
    "CR": r"current ratio|rasio lancar",
    "Adjusted CR": r"adjusted current ratio|rasio lancar yang disesuaikan",
    "DER": r"DER|debt (?:to )?equity(?: ratio)?|rasio utang terhadap ekuitas",
    "Stock to sales": r"stock to sales ratio",
    "ICR": r"interest coverage ratio",
    "Quick ratio": r"quick ratio",
}


def parse(raw):
    """Parse the proposed reading into typed fields or reject malformed output."""
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if value == []:
        return ()
    if (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(x, str) for x in value)
        and value[0] in ("<", ">", "<=", ">=")
        and re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,5})?", value[1])
    ):
        return value[0], Decimal(value[1])
    return None


def support(context, metric, raw):
    """Check that the cited passage supports the proposed metric and limit."""
    proposal = parse(raw)
    if proposal is None:
        return "invalid"
    if proposal == ():
        return "abstained"
    if metric not in ALIASES:
        return "unconfirmed"
    direction = "|".join(DIRECTIONS)
    label = ALIASES[metric]
    pattern = (
        rf"(?<!adjusted )(?<!adj )\b(?:({direction}) )?(?:{label})\b"
        rf"(?: \((?:cr|dscr|der|icr)\))? (?:at (?:the )?)?(?:({direction}) *)?"
        r"(?:(?:of|sebesar) )?(\d+(?:[.,]\d+)?) *(times|x|kali|%)"
    )
    found = set()
    for m in re.finditer(pattern, context, re.I):
        a, b, num, unit = m.groups()
        if bool(a) == bool(b):
            continue
        value = Decimal(num.replace(",", ".")) / (100 if unit == "%" else 1)
        found.add((DIRECTIONS[(a or b).lower()], value))
    if found == {proposal}:
        return "phrase match"
    return "unconfirmed"

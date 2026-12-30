"""Bounded phrase grammar for authored covenant packets."""

import re

from .finance import number

OPS = {
    ">=": [
        "at least",
        "not fall below",
        "never fall below",
        "paling sedikit",
        "no less than",
        "minimum",
        "not below",
        "minimum of",
        "floor of",
        "minimal",
        ">=",
        "≥",
    ],
    "<=": [
        "at most",
        "never exceed",
        "not exceed",
        "shall not be above",
        "no more than",
        "maximum",
        "maximum of",
        "not above",
        "maksimal",
        "<=",
        "≤",
    ],
    ">": ["strictly above", "greater than", "exceed", "above", ">"],
    "<": ["strictly below", "less than", "below", "<"],
}
LEX = {k: v for v, words in OPS.items() for k in words}
TERM = re.compile(
    r"(?<!\w)("
    + "|".join(map(re.escape, sorted(LEX, key=len, reverse=True)))
    + r")\s*(\d+(?:[.,]\d+)?)\s*(times|x|×|%)(?!\w)",
    re.I,
)


def parse(text):
    # Reject unfamiliar negations rather than matching a bare verb inside one.
    """Extract the comparison and decimal limit from supported wording."""
    remainder = TERM.sub("", text.lower())
    if re.search(r"\b(?:never|not|without|unless|except|no)\b", remainder):
        return None
    hits = TERM.findall(text)
    if len(hits) != 1:
        return None
    key, n, unit = hits[0]
    return LEX[key.lower()], number(n.replace(",", ".")) / (100 if unit == "%" else 1)


def applicable(d):
    """Keep all ties at the latest eligible effective date so conflicts stay visible."""
    matches = [
        s
        for s in d["clauses"]
        if all(d[k] == s[k] for k in ("facility", "lender", "borrower"))
        and s["signed"] is True
        and s["effective"] <= d["test"]
        and s["available"] <= d["review"]
    ]
    last = max((s["effective"] for s in matches), default=None)
    return [s for s in matches if s["effective"] == last]

"""Exact signed cross-foot checks on manually mapped statement rows."""

from decimal import Decimal

EQUATIONS = {
    "LAM": ("Current assets", 7, (1, 2, 3, 4, 5, 6)),
    "BOM": ("Current assets", 8, (1, 2, 3, 4, 5, 6, 7)),
    "PWK": ("Net trade receivables", 4, (2, 3)),
}


def required(code):
    """Identify the figures needed for the requested arithmetic check."""
    _, total, terms = EQUATIONS[code]
    return [f"{code}-{n:02d}" for n in (*terms, total)]


def reconcile(code, values):
    """Check reported totals against the available component values."""
    keys = required(code)
    missing = [
        k
        for k in keys
        if not values.get(k) or len(values[k]) != 2 or any(v in (None, "dash") for v in values[k])
    ]
    if missing:
        return dict(status="held", missing=missing)
    gaps = []
    for j in range(2):
        numbers = [Decimal(values[k][j]) for k in keys]
        gaps.append(sum(numbers[:-1]) - numbers[-1])
    return dict(status="difference" if any(gaps) else "balanced", gaps=[str(x) for x in gaps])

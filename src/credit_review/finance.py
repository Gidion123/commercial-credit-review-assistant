"""All inputs in the same unit and period. Never decide on display values."""

import re
from decimal import Decimal as D
from operator import ge, gt, le, lt

CASH = "cash / (principal + interest)"
FIELDS = {
    ("DSCR", CASH): ("cash", "principal", "interest"),
    ("DSCR", "EBIT / interest"): ("ebit", "interest"),
    ("CR", "current assets / current liabilities"): ("assets", "liabilities"),
    ("DER", "debt / equity"): ("debt", "equity"),
}


def number(s):
    """Parse a financial input without introducing binary floating-point rounding."""
    if not re.fullmatch(r"-?\d{1,14}(?:\.\d{1,8})?", str(s)):
        raise ValueError("Confirm numeric amounts and scale.")
    return D(s)


def calculate(metric, formula, values):
    """Compute the contract metric from figures for the same reporting period."""
    cols = FIELDS.get((metric, formula))
    if not cols:
        raise ValueError("Confirm the contractual definition.")
    for key in cols:
        if key not in values:
            raise ValueError("Provide the matching " + key + " amount.")
    n, *parts = [number(values[k]) for k in cols]
    if min(parts) < 0 or sum(parts) <= 0:
        raise ValueError("Reconcile the denominator before calculating.")
    return n, sum(parts)


def passes(n, d, op, limit):
    """Compare the underlying amounts without rounding the displayed ratio."""
    return {">": gt, ">=": ge, "<": lt, "<=": le}[op](n, limit * d)


def shock(n, d, v, p, bp, op, limit):
    """Reprice the stated floating exposure for its remaining months."""
    if not p:
        return {}
    if p.get("kind") == "fixed":
        return dict(stress="fixed", projected=str(n / d))
    if p.get("kind") != "floating" or op not in (">", ">="):
        return {}
    try:
        balance = number(p["average"])
        months = number(p["months"])
        coupon = number(p["percent"])
    except (KeyError, ValueError):
        return {}
    if (
        balance <= 0
        or not 0 < months <= 12
        or coupon < 0
        or balance * coupon / 100 != number(v["interest"])
    ):
        return {}
    # Compare scaled amounts before dividing, even for partial years.
    scaled = d * 120000 + balance * bp * months
    ok = passes(n * 120000, scaled, op, limit)
    return dict(
        stress="within" if ok else "shortfall",
        projected=str(n * 120000 / scaled),
        projected_cash_margin=str((n * 120000 - limit * scaled) / 120000),
        extra=str(balance * bp * months / 120000),
        projected_service=str(scaled / 120000),
        rate=str(coupon + D(bp) / 100),
    )

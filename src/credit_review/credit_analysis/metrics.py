"""Separate historical evidence from explicitly entered annual scenarios."""

from decimal import Decimal as D
import re


def decimal_value(x, negative=False):
    """Parse an optional assumption and reject a disallowed negative value."""
    if x is None or x == "":
        return None
    if not re.fullmatch(r"-?\d{1,19}(?:\.\d{1,6})?", str(x)):
        raise ValueError("Invalid decimal amount")
    value = D(str(x))
    if not negative and value < 0:
        raise ValueError("Expected a nonnegative amount")
    return value


def ratio(a, b):
    """Leave the ratio undefined when its denominator cannot support division."""
    if a is None or b is None or b <= 0:
        return None
    return str(round(a / b, 3))


def period(record, j):
    """Calculate indicators for one of the two reported periods."""

    def val(key):
        """Read a field for the selected year without filling gaps."""
        row = record["fields"].get(key)
        return D(row["values"][j]) if row else None

    sales, pbt, profit, cfo, closing, cash, tax, cost, equity, liabilities = [
        val(k)
        for k in (
            "sales",
            "pbt",
            "profit",
            "cfo",
            "closing",
            "cash",
            "tax",
            "cost",
            "equity",
            "liabilities",
        )
    ]
    checks = {}

    def check(k, values, fn):
        """Run an identity only when all required fields are present."""
        checks[k] = "missing" if None in values else "match" if fn(*values) else "difference"

    check("Closing cash vs balance sheet", [closing, cash], lambda x, y: x == y)
    check("Pretax profit plus signed tax vs profit", [pbt, tax, profit], lambda x, y, z: x + y == z)
    if j == 0:
        opening = val("opening")
        last = D(record["fields"]["closing"]["values"][1]) if closing is not None else None
        check("Opening cash vs prior close", [opening, last], lambda x, y: x == y)
    expense = -cost if cost is not None and cost < 0 else None
    return dict(
        checks=checks,
        margin=ratio(profit, sales),
        conversion=ratio(cfo, profit),
        leverage=ratio(liabilities, equity),
        finance_cover=ratio(pbt + expense, expense) if pbt is not None and expense else None,
    )


def assessment(record):
    """Assess completeness and accounting consistency across statements."""
    periods = [period(record, j) for j in range(2)]
    required = ["sales", "pbt", "profit", "cfo", "closing", "cash"]
    missing = [k for k in required if k not in record["fields"]]
    check = all(c == "match" for p in periods for c in p["checks"].values())
    return dict(
        periods=periods,
        missing=missing,
        state="verified checks" if check and not missing and record["basis"] else "manual review",
    )


def scenario(record, inputs):
    """Annual parallel rate shift, no tax shield, hedging or balance changes."""
    vals = {
        k: decimal_value(inputs.get(k), k == "cfads")
        for k in ["debt", "interest", "da", "cfads", "principal", "floating", "bps"]
    }
    debt, interest, da, cfads, principal, floating, bps = vals.values()
    if bps is not None and bps > 2000:
        raise ValueError("Shock exceeds scenario range")
    if floating is not None and debt is not None and floating > debt:
        raise ValueError("Floating exposure exceeds debt")

    def read(key):
        """Read the latest value used in the sensitivity calculation."""
        if key in record["fields"]:
            return D(record["fields"][key]["values"][0])

    equity = read("equity")
    pbt = read("pbt")
    ebit = pbt + interest if None not in (pbt, interest) else None
    ebitda = ebit + da if None not in (ebit, da) else None
    service = principal + interest if None not in (principal, interest) else None
    extra = floating * bps / D(10000) if None not in (floating, bps) else None
    new_interest = interest + extra if None not in (interest, extra) else None
    new_service = service + extra if None not in (service, extra) else None

    def fmt(x):
        """Serialize a scenario result without scientific notation."""
        return format(x, "f") if x is not None else None

    return dict(
        der=ratio(debt, equity),
        ebitda=fmt(ebitda),
        extra=fmt(extra),
        icr=ratio(ebit, interest),
        stressed_icr=ratio(ebit, new_interest),
        dscr=ratio(cfads, service),
        stressed_dscr=ratio(cfads, new_service),
    )

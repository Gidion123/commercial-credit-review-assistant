"""No imputation from a book liability to a contractual payment."""

from decimal import Decimal as D
from credit_review.credit_analysis.metrics import decimal_value, ratio


def overview(result):
    """Summarize the balances found without inferring scheduled repayments."""
    f = result["fields"]

    def subtotal(keys):
        """Sum only available nonnegative components and keep absent totals unknown."""
        numbers = [f[k]["value"] for k in keys if k in f]
        return sum(numbers) if numbers and all(x >= 0 for x in numbers) else None

    pbt = f.get("pbt", {}).get("value")
    cost = f.get("cost", {}).get("value")
    cover = (
        ratio(D(pbt - cost), D(-cost))
        if pbt is not None and cost is not None and cost < 0
        else None
    )
    signed = [f[k]["value"] for k in ["due_bank", "due_short", "due_long"] if k in f]
    due = (
        sum(abs(x) for x in signed)
        if signed and (all(x >= 0 for x in signed) or all(x <= 0 for x in signed))
        else None
    )
    return dict(
        bank=subtotal(["short", "current", "long"]),
        near=subtotal(["short", "current"]),
        leases=subtotal(["lease_cur", "lease_long"]),
        due=None if "due_bank" in f and ("due_short" in f or "due_long" in f) else due,
        finance_proxy=cover,
        complete_debt_verified=False,
        contract_test=False,
    )


def stress(result, inputs):
    """Calculate coverage from explicit cash flow and debt-service assumptions."""

    def val(k):
        """Validate one assumption, permitting negative operating cash availability."""
        return decimal_value(inputs.get(k), k == "cfads")

    principal, cash, available, floating, total, shock, expense, da = map(
        val, ["principal", "cash_interest", "cfads", "floating", "debt", "bps", "expense", "da"]
    )
    if shock is not None and shock > 500:
        raise ValueError("Rate shock exceeds 500 bp")
    if total is not None and floating is not None and floating > total:
        raise ValueError("Floating exposure exceeds debt")
    if principal is not None and total is not None and principal > total:
        raise ValueError("Scheduled principal exceeds debt")
    service = principal + cash if None not in (principal, cash) else None
    extra = floating * shock / D(10000) if None not in (floating, shock, total) else None
    pbt = result["fields"].get("pbt", {}).get("value")
    ebit = D(pbt) + expense if None not in (pbt, expense) else None

    def add(x, y):
        """Keep the total unknown if either payment component is missing."""
        return x + y if None not in (x, y) else None

    def fmt(x):
        """Format a known amount as a plain decimal string."""
        return format(x, "f") if x is not None else None

    return dict(
        hypothetical=True,
        service=fmt(service),
        increment=fmt(extra),
        dscr=ratio(available, service),
        stressed_dscr=ratio(available, add(service, extra)),
        icr=ratio(ebit, expense),
        stressed_icr=ratio(ebit, add(expense, extra)),
        ebitda=fmt(add(ebit, da)),
    )


def historical(report, extra, bps):
    """Estimate repricing from a supported historical split and a rate shock."""
    shift = decimal_value(bps)
    if shift is None or shift > 500:
        raise ValueError("Enter a shock from 0 to 500 bp")

    def val(k):
        """Read an optional value from the supplementary disclosures."""
        return extra.get(k, {}).get("value")

    floating = val("floating")
    earnings = val("operating")
    da = val("depreciation")
    return dict(
        ebitda_proxy=earnings - da if None not in (earnings, da) and da <= 0 else None,
        full_repricing=format(D(floating) * shift / D(10000), "f")
        if floating is not None
        else None,
        bps=int(shift),
        assumption="All disclosed floating loans reprice for one year, before hedging and tax.",
    )

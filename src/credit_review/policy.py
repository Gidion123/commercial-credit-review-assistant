"""Resolve the governing clause before calculating a covenant or a rate scenario."""

from decimal import localcontext

from .baseline import applicable, parse
from .finance import CASH, calculate, number, passes, shock


class Unsupported(ValueError):
    """Reject a proposed citation or condition before using it."""


def review(d, bp=50, proposal=None):
    """Evaluate one packet with local decimal precision and an optional proposed clause."""
    with localcontext() as ctx:
        ctx.prec = 64
        return _review(d, bp, proposal)


def _review(d, bp, proposal):
    """Resolve the controlling clause before checking accounts, headroom and follow-up."""
    out = dict(
        action="request",
        actual=None,
        stress="unavailable",
        ref=None,
        op=None,
        limit=None,
        follow="Obtain the applicable signed agreement and amendment history.",
    )
    terms = applicable(d)
    if len(terms) != 1 or not parse(terms[0]["term"]):
        if proposal is not None and proposal != []:
            raise Unsupported("unresolved clause")
        if len(terms) > 1:
            out.update(
                action="escalate", follow="Reconcile competing signed clauses before calculating."
            )
        return out
    s = terms[0]
    op, limit = parse(s["term"])
    if proposal is not None:
        if not (
            isinstance(proposal, list)
            and len(proposal) == 3
            and proposal[:2] == [s["ref"], op]
            and isinstance(proposal[2], str)
            and number(proposal[2]) == limit
        ):
            raise Unsupported("unverified model evidence")
    out.update(ref=s["ref"], metric=s["metric"], formula=s["formula"], limit=str(limit), op=op)
    f = d["facts"]
    if d.get("waiver") == "unverified":
        out.update(
            action="escalate", follow="Obtain signed relief covering this facility and date."
        )
    if f["scope"] != s["scope"] or f["borrower"] != s["borrower"]:
        out["follow"] = (
            "Request "
            + s["borrower"]
            + "’s "
            + s["scope"]
            + " accounts and matching debt schedule."
        )
        return out
    if f["period"] != d["test"] or f["available"] > d["review"]:
        out["follow"] = "Request matching financials available by the review date."
        return out
    if f["units"] not in ("IDR million", "IDR billion", "IDR"):
        out["follow"] = "Verify the currency and scale of each amount."
        return out
    try:
        n, den = calculate(s["metric"], s["formula"], f["values"])
    except ValueError as e:
        out["follow"] = str(e)
        return out
    ok = passes(n, den, op, limit)
    out.update(
        actual=str(n / den),
        numerator=str(n),
        denominator=str(den),
        margin=str((n / den - limit) * (1 if op.startswith(">") else -1)),
    )
    if out["action"] != "escalate":
        out.update(
            action="continue" if ok else "escalate",
            follow="Confirm the source and complete remaining review checks."
            if ok
            else "Verify any signed waiver or amendment covering this facility and test date.",
        )
    if s["formula"] == CASH:
        out.update(shock(n, den, f["values"], d.get("pricing"), bp, op, limit))
    return out

"""Explicitly separate carrying amounts from disclosure leads and payments."""

from ..debt.review import comparison

SLOTS = {
    "short": "Short-term bank debt",
    "current": "Current portion of long-term bank debt",
    "long": "Non-current bank debt",
    "lease_cur": "Current lease liabilities",
    "lease_long": "Non-current lease liabilities",
}


def coverage(debt):
    """Map reported balances to distinct categories without treating gaps as zero."""
    report = debt["report"]
    by_slot = {}
    for key in SLOTS:
        item = report["fields"].get(key)
        if item is not None:
            by_slot[key] = dict(
                value=item["value"],
                page=item["page"],
                source="section" if item.get("method") else "statement",
            )
    return dict(
        found=by_slot,
        unresolved=[k for k in SLOTS if k not in by_slot],
        complete_schedule=False,
        lexical_pages=[row["page"] for row in debt["notes"]["notes"][:3]],
    )


def rerank(debt, worker):
    """Compare candidate maturity pages without changing the extracted balances."""
    prior = debt["notes"]["notes"]
    if not prior:
        raise ValueError("No candidate pages")
    result = comparison(debt, worker)
    pages = [r["page"] for r in result["pages"]]
    if sorted(pages) != sorted(r["page"] for r in prior):
        raise ValueError("Unexpected candidate set")
    return dict(
        code=debt["code"],
        sha256=debt["source"]["sha256"],
        pages=pages[:3],
        model_ms=result["model_ms"],
        binding=False,
    )

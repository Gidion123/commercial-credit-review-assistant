"""Run the checked reader with an injected local Qwen selector."""

import hashlib
from .anchors import select, snippets, check_bank
from .safety import needs_local_check


def menu(rows, q):
    """List distinct phrases eligible for the requested metric."""
    seen = set()
    items = []
    for r in rows:
        if r["entity"] != q["entity"] or not check_bank(q["bank"], r["lender"]):
            continue
        key = (r["metric"], r["op"], float(r["value"]))
        if key not in seen:
            seen.add(key)
            items.append(r)
    return items


def fields(r):
    """Keep the source page, comparison, value and position for review."""
    return dict(page=r["page"], op=r["op"], value=r["value"], pos=r["pos"]) if r else None


def scoped(ask, rows, pages, q):
    """Narrow selection by borrower and lender before asking the reader."""
    status, best = select(rows, q)
    opts = menu(rows, q)
    if best and 0 < len(opts) <= 9:
        raw, ms = ask(opts, q)
    else:
        raw, ms = ("", 0)
    picked = opts[int(raw) - 1] if raw in {str(i + 1) for i in range(len(opts))} else None
    valid = bool(
        picked
        and best
        and picked["metric"] == q["metric"]
        and picked["entity"] == q["entity"]
        and check_bank(q["bank"], picked["lender"])
        and picked["op"] == best["op"]
        and float(picked["value"]) == float(best["value"])
    )
    if best:
        status = "review candidate" if valid else "model disagreement"
    if len(opts) > 9:
        status = "too many candidates"
    digest = hashlib.sha256(str([snippets(pages, r) for r in opts]).encode()).hexdigest()
    return dict(
        raw=raw,
        ms=ms,
        status=status,
        count=len(opts),
        digest=digest,
        rules=fields(best),
        selector=fields(picked),
        checked=fields(picked) if valid else None,
    )


def review(ask, rows, pages, q):
    """Apply the final facility checks to the scoped candidate."""
    result = scoped(ask, rows, pages, q)
    if needs_local_check(pages, q, result["checked"]):
        result.update(checked=None, status="facility uncertain")
    return result

"""Score a response against its annotated lender, source and numeric term."""

from decimal import Decimal
from math import ceil


def score(traces, refs):
    """Grade a candidate against the required issuer and term."""
    assert len(traces) == len(refs) and set(refs) == {x["id"] for x in traces}
    rows = []
    for trace in traces:
        i = trace["id"]
        g = refs[i]
        for key in ("legacy", "rules", "selector", "checked"):
            reply = trace["legacy"]["answer"] if key == "legacy" else trace["scope"][key]
            positive = g["page"] is not None
            where = bool(
                reply
                and reply["page"] == g["page"]
                and g.get("from", 0) <= reply["pos"] < g.get("to", 100000)
            )
            exact = bool(
                where and reply["op"] == g["op"] and Decimal(reply["value"]) == Decimal(g["value"])
            )
            ms = (
                (trace["legacy"] if key == "legacy" else trace["scope"])["ms"]
                if key != "rules"
                else None
            )
            rows.append(
                dict(
                    id=i,
                    method=key,
                    positive=positive,
                    exact=exact,
                    wrong_scope=positive and bool(reply) and not where,
                    wrong_value=where and not exact,
                    miss=positive and not reply,
                    unsupported=not positive and bool(reply),
                    ms=ms,
                )
            )
    return rows


def summarize(scores):
    """Aggregate attribution errors and withheld responses."""
    result = {}
    for name in dict.fromkeys(x["method"] for x in scores):
        group = [x for x in scores if x["method"] == name]
        stats = {
            k: sum(x[k] for x in group)
            for k in ("positive", "exact", "wrong_scope", "wrong_value", "miss", "unsupported")
        }
        stats["controls"] = len(group) - stats["positive"]
        times = sorted(x["ms"] for x in group if x["ms"])
        stats.update(
            calls=len(times),
            p50=times[ceil(len(times) * 0.5) - 1] if times else None,
            p95=times[ceil(len(times) * 0.95) - 1] if times else None,
        )
        result[name] = stats
    return result

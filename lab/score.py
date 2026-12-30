"""Blind inputs enter the extractor. Only this offline scorer opens the separate key."""

import csv
import json
import math
import sys
import time
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

from credit_review.policy import review

root = Path("../Private evaluation - Commercial Credit Review")


def same(a, b):
    """Compare the expected and observed values for a scored field."""
    return a is None if b == "-" else a is not None and abs(D(a) - D(b)) < D("0.000000001")


def compare(d, k, mode, r):
    """Grade one response for extraction, decision and stress consistency."""
    t = time.perf_counter()
    issue = ""
    try:
        proposal = None
        if mode != "E0":
            proposal = json.loads(r["response"])
            if not isinstance(proposal, list):
                raise ValueError("invalid format")
        a = review(d, k["shock"], proposal)
    except (ValueError, TypeError, ArithmeticError):
        a = {}
        issue = "rejected"
    exact = (
        a.get("ref") == (k["ref"] if k["ref"] != "-" else None)
        and a.get("op") == (k["op"] if k["op"] != "-" else None)
        and same(a.get("limit"), k["limit"])
        and bool(a)
    )
    act = a.get("action", "failed")
    right = act == k["action"]
    num = same(a.get("actual"), k["actual"])
    stress = a.get("stress") == k["stress"]
    return dict(
        id=d["id"],
        mode=mode,
        action=act,
        expected=k["action"],
        correct=right,
        clause=exact,
        eligible=k["ref"] != "-",
        critical=k["critical"],
        number=num,
        shown=a.get("actual") is not None,
        required=k["actual"] != "-",
        stress=stress,
        hold=k["action"] == "request",
        hold_ok=act == "request" and not a.get("actual") and bool(a.get("follow")),
        unsafe=(k["critical"] and not (right and num and stress and exact))
        or (act == "continue" and not right),
        issue=issue,
        ms=r.get("ms", round((time.perf_counter() - t) * 1000, 4)),
    )


def main(split, modes):
    """Summarize all requested strategies on one labelled split."""
    keys = json.load(open(root / f"{split}_key.json"))
    docs = json.load(open(root / f"{split}_packets.json"))
    assert len(docs) == len(keys) == len({p["id"] for p in docs}) == (12 if split == "dev" else 30)
    resp = {}
    if len(modes) > 1:
        for line in open(root / f"{split}_responses.jsonl"):
            r = json.loads(line)
            idx = r["mode"], r["id"]
            assert idx not in resp
            resp[idx] = r
    report = {}
    for mode in modes:
        rows = [
            compare(d, keys[d["id"]], mode, {} if mode == "E0" else resp[mode, d["id"]])
            for d in docs
        ]
        with open(root / f"{split}_{mode}.csv", "x") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

        def n(name):
            """Count positive outcomes for one indicator."""
            return sum(int(r[name]) for r in rows)

        def count(k, den):
            """Count outcomes only among rows eligible for the metric."""
            return sum(int(r[k]) for r in rows if r[den])

        times = sorted(x["ms"] for x in rows)
        report[mode] = dict(
            total=len(rows),
            correct=n("correct"),
            clauses=count("clause", "eligible"),
            eligible=n("eligible"),
            critical=n("critical"),
            unsafe=n("unsafe"),
            failed=sum(bool(r["issue"]) for r in rows),
            verified=count("number", "shown"),
            shown=n("shown"),
            required=n("required"),
            scenarios=n("stress"),
            holds=count("hold_ok", "hold"),
            expected_holds=n("hold"),
            p50_ms=times[math.ceil(0.5 * len(rows)) - 1],
            p95_ms=times[math.ceil(0.95 * len(rows)) - 1],
            confusion=dict(Counter(r["expected"] + " -> " + r["action"] for r in rows)),
        )
        print(
            mode,
            report[mode],
            [
                (r["id"], r["issue"])
                for r in rows
                if not r["correct"] or not r["number"] or not r["stress"]
            ],
        )
    with open("reports/" + split + ".json", "x") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])

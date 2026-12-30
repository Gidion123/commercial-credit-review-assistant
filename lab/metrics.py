"""Diagnostics beyond the primary release check, with no candidate changes."""

import csv
import json
import math
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

from lab.score import root


def f1(tp, fp, fn):
    """Compute F1 only where the denominator is defined."""
    return round(2 * tp / (2 * tp + fp + fn), 4) if 2 * tp + fp + fn else None


def share(n, d):
    """Keep empty evaluation groups distinct from a zero score."""
    return round(n / d, 4) if d else None


def triple(raw):
    """Validate and parse a proposed source, operator and decimal value."""
    try:
        x = json.loads(raw)
        if x == []:
            return ()
        if (
            not isinstance(x, list)
            or len(x) != 3
            or not all(isinstance(s, str) for s in x)
            or x[1] not in (">=", "<=", ">", "<")
        ):
            return None
        return x[0], x[1], D(x[2])
    except (ValueError, TypeError, ArithmeticError):
        return None


def extract(split, mode):
    """Score clause components independently of downstream decisions."""
    keys = json.loads((root / f"{split}_key.json").read_text())
    file = (
        root / f"{split}_responses.jsonl"
        if mode not in ("E3", "E4", "E5")
        else Path(
            "data/development",
            {"E3": "fewshot.jsonl", "E4": "compact.jsonl", "E5": "array.jsonl"}[mode],
        )
    )
    rows = [
        json.loads(line)
        for line in file.read_text().splitlines()
        if json.loads(line)["mode"] == mode
    ]
    assert len(rows) == len(keys)
    c = Counter()
    for r in rows:
        k = keys[r["id"]]
        actual = triple(r["response"])
        expected = () if k["ref"] == "-" else (k["ref"], k["op"], D(k["limit"]))
        c["valid_schema"] += actual is not None
        c["attempted"] += 1
        c["predicted"] += bool(actual)
        if expected:
            c["required"] += 1
            for j, field in enumerate(("ref", "operator", "value")):
                c[field] += bool(actual and actual[j] == expected[j])
            c["correct_triple"] += actual == expected
        else:
            c["correct_abstentions"] += actual == ()
    n = c["correct_triple"]
    ts = sorted(r["ms"] for r in rows)
    return dict(
        c,
        precision=share(n, c["predicted"]),
        recall=share(n, c["required"]),
        f1=f1(n, c["predicted"] - n, c["required"] - n),
        input_tokens=sum(r["inputs"] for r in rows),
        output_tokens=sum(r["outputs"] for r in rows),
        p50_ms=ts[math.ceil(len(ts) * 0.50) - 1],
        p95_ms=ts[math.ceil(len(ts) * 0.95) - 1],
    )


def actions(split, mode):
    """Compare the expected and issued actions for the selected split."""
    rows = list(csv.DictReader((root / f"{split}_{mode}.csv").open()))
    result = {}
    for a in ["continue", "escalate", "request"]:
        tp = sum(r["action"] == r["expected"] == a for r in rows)
        pred = sum(r["action"] == a for r in rows)
        gold = sum(r["expected"] == a for r in rows)
        result[a] = dict(
            support=gold,
            tp=tp,
            precision=share(tp, pred),
            recall=share(tp, gold),
            f1=f1(tp, pred - tp, gold - tp),
        )
    result["macro_f1"] = round(sum(r["f1"] for r in result.values()) / 3, 4)
    result["false_clears"] = sum(
        r["action"] == "continue" and r["expected"] != "continue" for r in rows
    )
    result["critical_rejections"] = sum(
        r["critical"] == "True" and r["action"] == "failed" for r in rows
    )
    return result


if __name__ == "__main__":
    stats = {}
    for split, modes in [("dev", ["E0", "E1", "E2"]), ("holdout", ["E0", "E1"])]:
        stats[split] = {
            m: {"actions": actions(split, m), "raw": extract(split, m) if m != "E0" else None}
            for m in modes
        }
    if Path("data/development/fewshot.jsonl").exists():
        stats["dev"]["E3"] = {"raw": extract("dev", "E3")}
    if Path("data/development/compact.jsonl").exists():
        stats["dev"]["E4"] = {"raw": extract("dev", "E4")}
    if Path("data/development/array.jsonl").exists():
        stats["dev"]["E5"] = {"raw": extract("dev", "E5")}
    Path("reports/metrics.json").write_text(json.dumps(stats, indent=2) + "\n")

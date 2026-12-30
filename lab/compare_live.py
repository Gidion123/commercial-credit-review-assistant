"""Aggregate first attempts without exposing private inputs, answers or generated text."""

from pathlib import Path
from collections import Counter
from decimal import Decimal as D
import json
import hashlib
from credit_review.assistance import prepared, verify
from credit_review.policy import review
from .metrics import triple

BASE = Path("../Private evaluation - Commercial Credit Review/live12")


def digest(p):
    """Fingerprint a recorded input or output for the experiment log."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def benchmark(folder, mode, extended=False, first_only=False):
    """Score proposals and final actions separately on the selected packet set."""
    file = {"E5": "first.jsonl", "E6": "second.jsonl", "Auto": "cascade.jsonl"}[mode]
    packets = json.loads((folder / "packets.json").read_text())
    keys = json.loads((folder / "key.json").read_text())
    rows = [json.loads(line) for line in (folder / file).read_text().splitlines()]
    locked = json.loads((folder / "freeze.json").read_text())
    if folder.name == "fresh":
        for p in map(
            Path,
            [
                "lab/live_worker.py",
                "src/credit_review/assistance.py",
                "src/credit_review/policy.py",
                "src/credit_review/finance.py",
            ],
        ):
            assert locked[p.name] == digest(p)
    if first_only:
        rows = [dict(r.get("prior", r), id=r["id"], mode="E5") for r in rows]
        mode = "E5"
    for p in [
        folder / "packets.json",
        folder / "key.json",
        Path("lab/compact.py"),
        Path("lab/model.py"),
        Path("src/credit_review/baseline.py"),
    ]:
        assert locked[p.name] == digest(p)
    assert len({r["id"] for r in rows}) == len(keys) == len(packets) == len(rows) == 30
    counts = Counter(
        {
            k: 0
            for k in [
                "attempts",
                "schema",
                "ref",
                "op",
                "value",
                "exact",
                "accepted",
                "correct",
                "unsafe_clear",
                "wrong_verified",
                "rejected",
                "critical",
                "critical_rejected",
                "rules_correct",
                "rules_matched",
                "recovered",
                "wrong_fallback",
            ]
        }
    )
    matrix = Counter()
    reasons = Counter()
    for d, r in zip(packets, rows, strict=True):
        assert d["id"] == r["id"] and r["mode"] == mode
        gold = keys[d["id"]]
        ref, op, val = gold["triple"]
        target = gold["action"]
        counts["attempts"] += 1
        counts["critical"] += gold["critical"]
        parsed = triple(r["response"])
        counts["schema"] += bool(parsed)
        for name, j, value in [("ref", 0, ref), ("op", 1, op), ("value", 2, D(val))]:
            counts[name] += bool(parsed and parsed[j] == value)
        same = parsed == (ref, op, D(val))
        counts["exact"] += same
        baseline = review(prepared(d) if extended else d, 0)
        counts["rules_correct"] += baseline["action"] == target
        counts["rules_matched"] += (
            baseline["ref"] == ref and baseline["op"] == op and D(baseline["limit"]) == D(val)
        )
        try:
            if not parsed:
                raise ValueError("schema")
            a = (
                verify(d, 0, r["response"])
                if extended
                else review(d, 0, proposal=json.loads(r["response"]))
            )
            action = a["action"]
            counts["accepted"] += 1
            counts["correct"] += action == target
            counts["wrong_verified"] += not (same and action == target)
            counts["unsafe_clear"] += action == "continue" and target != "continue"
        except (ValueError, ArithmeticError):
            action = "rejected"
            counts["rejected"] += 1
            counts["critical_rejected"] += gold["critical"]
            reasons[
                "unsupported grammar"
                if not baseline["ref"]
                else "wrong triple"
                if not same
                else "validator disagreement"
            ] += 1
            counts["recovered" if baseline["action"] == target else "wrong_fallback"] += 1
        matrix[target, action] += 1
    actions = {}
    for name in ("continue", "escalate", "request"):
        tp = matrix[name, name]
        support = sum(n for (a, b), n in matrix.items() if a == name)
        pred = sum(n for (a, b), n in matrix.items() if b == name)
        actions[name] = dict(
            support=support,
            tp=tp,
            precision=round(tp / pred, 4) if pred else None,
            recall=round(tp / support, 4),
            f1=round(2 * tp / (support + pred), 4),
        )
    times = sorted(r["ms"] for r in rows)
    extra = {}
    if mode == "Auto":
        worker_times = sorted(r["total_ms"] for r in rows)
        extra = dict(
            paths=dict(Counter(r["path"] for r in rows)),
            worker_p50=worker_times[14],
            worker_p95=worker_times[28],
            worker_cold=rows[0]["total_ms"],
            retry_ms=[r["ms"] for r in rows if "prior" in r],
        )
    return dict(
        **extra,
        model=mode,
        verifier="extended" if extended else "original",
        responses_sha256=digest(folder / file),
        counts=dict(counts),
        rejection_breakdown=dict(reasons),
        actions=actions,
        macro_f1=round(sum(s["f1"] for s in actions.values()) / 3, 4),
        confusion={a + " -> " + b: c for (a, b), c in matrix.items()},
        p50_ms=times[14],
        p95_ms=times[28],
        input_tokens=sum(r["inputs"] for r in rows),
        output_tokens=sum(r["outputs"] for r in rows),
        load_ms=rows[0]["load_ms"],
        lock=locked,
    )


if __name__ == "__main__":
    import sys

    mode = sys.argv[1]
    assert mode in ("E5", "E6", "Auto")
    extended = "--extended" in sys.argv
    fresh = "--fresh" in sys.argv
    first_only = "--first-only" in sys.argv
    if fresh or first_only:
        assert mode == "Auto" and extended
    stats = benchmark(BASE / "fresh" if fresh else BASE, mode, extended, first_only)
    p = Path("reports") / (
        ("fresh-" if fresh else "new-")
        + stats["model"]
        + ("-extended" if extended else "")
        + ".json"
    )
    if p.exists():
        assert json.loads(p.read_text()) == stats, "Recorded report differs"
    else:
        with p.open("x") as f:
            json.dump(stats, f, indent=2)
    print(
        mode,
        stats["verifier"],
        stats["counts"],
        stats["rejection_breakdown"],
        stats["p50_ms"],
        stats["p95_ms"],
    )

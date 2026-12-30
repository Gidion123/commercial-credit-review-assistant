"""Post-development, one-condition language probe. No facility matching or action claims."""

import json
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

from credit_review.baseline import parse
from lab import compact

v = Path("../Private evaluation - Commercial Credit Review")
items = json.loads((v / "challenge.json").read_text())
docs = []
for ref, term, _, _ in items:
    fields = dict(borrower=ref, facility="Z", lender="Probe")
    docs.append(
        dict(
            id=ref,
            **fields,
            test="2025-12-31",
            review="2026-04-01",
            clauses=[
                dict(
                    **fields,
                    ref=ref,
                    term=term,
                    signed=True,
                    available="2024-01-01",
                    effective="2025-01-01",
                )
            ],
        )
    )
out = (v / "challenge_responses.jsonl").resolve()
# Reuse the exact E5 function against a temporary, label-free input set.
if __name__ == "__main__":
    import os

    home = Path.cwd()
    with TemporaryDirectory() as folder:
        p = Path(folder) / "data/development"
        p.mkdir(parents=True)
        (p / "packets.json").write_text(json.dumps(docs))
        try:
            os.chdir(folder)
            compact.trial(out, "E5")
        finally:
            os.chdir(home)
    records = [json.loads(line) for line in out.read_text().splitlines()]
    summary = {}
    for approach in ("rules", "E5"):
        counts = dict(correct=0, wrong=0, withheld=0)
        for (ref, term, op, val), r in zip(items, records, strict=True):
            assert ref == r["id"]
            if approach == "rules":
                parsed = parse(term)
                candidate = (ref, *parsed) if parsed else None
            else:
                try:
                    proposal = json.loads(r["response"])
                    assert (
                        isinstance(proposal, list)
                        and len(proposal) == 3
                        and all(isinstance(i, str) for i in proposal)
                    )
                    candidate = (proposal[0], proposal[1], D(proposal[2]))
                except (ValueError, AssertionError, ArithmeticError):
                    candidate = None
            counts[
                "withheld"
                if candidate is None
                else "correct"
                if candidate == (ref, op, D(val))
                else "wrong"
            ] += 1
        summary[approach] = counts
    times = sorted(r["ms"] for r in records)
    summary.update(p50_ms=times[5], p95_ms=times[-1])
    Path("reports/language-probe.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)

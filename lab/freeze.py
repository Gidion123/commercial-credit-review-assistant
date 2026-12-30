"""One-time local integrity check. No answer material is exported."""

from pathlib import Path
import json
import hashlib

v = Path("../Private evaluation - Commercial Credit Review")


def read(name):
    """Read an evaluation input from the study directory."""
    return json.loads((v / name).read_text())


d = read("holdout_packets.json")
k = read("holdout_key.json")
assert len(d) == len(k) == 30 and set(k) == {x["id"] for x in d}
assert len({x["borrower"] for x in d + read("dev_packets.json")}) == 42
budget = dict(
    ordinary=(6, 0),
    assignment=(5, 2),
    version=(4, 2),
    definition=(4, 2),
    pricing=(5, 2),
    missing=(4, 1),
    untrusted=(2, 1),
)
for g, (n, c) in budget.items():
    group = [r for r in k.values() if r["group"] == g]
    assert len(group) == n and sum(r["critical"] for r in group) == c
for x in d:
    y = k[x["id"]]
    assert y["reason"] and y["action"] in ["escalate", "request", "continue"]
    assert y["ref"] == "-" or y["ref"] in {s["ref"] for s in x["clauses"]}
    assert not set(x) & {"action", "answer", "critical", "expected"}
    assert x["test"] <= x["review"]
    assert len(set(s["ref"] for s in x["clauses"])) == len(x["clauses"])
files = [
    v / "holdout_packets.json",
    v / "holdout_key.json",
    Path("lab/model.py"),
    Path("lab/frozen_v1/score.py.snapshot"),
    Path("lab/frozen_v1/baseline.py.snapshot"),
    *[Path("src/credit_review") / (x + ".py") for x in ("finance", "policy")],
]
manifest = {
    p.name.removesuffix(".snapshot"): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
}
path = Path("reports/frozen.json")
if path.exists():
    assert json.loads(path.read_text()) == manifest
else:
    path.write_text(json.dumps(manifest, indent=2) + "\n")
print(
    "Release 1.0.0 · verified 30 cases, 10 critical, 7 challenge families, separate issuers, E0 + E1"
)

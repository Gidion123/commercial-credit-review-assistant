"""Summarize measured development results. Never publish a private packet or key."""

import json
from pathlib import Path

v = Path("../Private evaluation - Commercial Credit Review")
runs = json.loads(Path("reports/dev.json").read_text())
keys = json.loads((v / "dev_key.json").read_text())
assert len(keys) == 12
lines = [
    "# Development results",
    "",
    "First response only. Medians and p95 use nearest ranks, in milliseconds.",
    "",
    "| Method | Correct action | Matched clause | Rejected | Median | p95 |",
    "|---|---:|---:|---:|---:|---:|",
]
for m, r in runs.items():
    lines.append(
        f"| {m} | {r['correct']}/12 | {r['clauses']}/12 | {r['failed']} | {r['p50_ms']} | {r['p95_ms']} |"
    )
issues = []
for line in (v / "dev_responses.jsonl").read_text().splitlines():
    item = json.loads(line)
    key = keys[item["id"]]
    try:
        p = json.loads(item["response"])
    except ValueError:
        p = []
    if not isinstance(p, list) or len(p) != 3:
        reason = "schema"
    elif p[0] != key["ref"]:
        reason = "wrong source"
    elif p[1] != key["op"]:
        reason = "wrong comparator"
    elif str(p[2]).rstrip("0").rstrip(".") != key["limit"].rstrip("0").rstrip("."):
        reason = "check value"
    else:
        continue
    issues.append((item["mode"], item["id"], reason))
lines += ["", "| Prompt | Development case | First discrepancy |", "|---|---|---|"]
lines.extend("| " + " | ".join(i) + " |" for i in issues)
lines += [
    "",
    "A rejected proposal earns no action credit. Correct results after a fallback are excluded. A larger model was outside this comparison.",
]
print("\n".join(lines))
Path("docs/Development.md").write_text("\n".join(lines) + "\n")

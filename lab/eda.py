"""Diagnostics restricted to development packets. Run from repository root."""

import csv
import json
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = Path("reports/tables")


def write(name, rows):
    """Write the exploratory results to the study workspace."""
    with (out / (name + ".csv")).open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


docs = list(csv.DictReader(open("data/research/sources.csv")))
write(
    "groups", [dict(issuer=k, documents=n) for k, n in Counter(x["issuer"] for x in docs).items()]
)
cases = json.load(open("../Private evaluation - Commercial Credit Review/dev_packets.json"))
keys = json.load(open("../Private evaluation - Commercial Credit Review/dev_key.json"))
assert len(cases) == len(keys) == 12 and len({x["borrower"] for x in cases}) == 12
assert list(sorted(Counter(k["group"] for k in keys.values()).values())) == [1, 1, 1, 2, 2, 2, 3]
coverage = []
ambiguity = []
boundary = []
for d in cases:
    i = d["id"]
    f = d["facts"]
    cs = d["clauses"]
    k = keys[i]
    s = next(x for x in cs if x["ref"] == k["ref"])
    assert all(s[x] == d[x] for x in ("borrower", "lender", "facility"))
    assert s["signed"] and s["available"] <= d["review"] and s["effective"] <= d["test"]
    match = f["scope"] == s["scope"] and f["borrower"] == d["borrower"]
    unit = f["units"] == "IDR million"
    pricing = (
        "NA" if s["formula"] != "cash / (principal + interest)" else ("P" if d["pricing"] else "M")
    )
    coverage.append(
        dict(
            id=i,
            borrower="P" if d["borrower"] else "M",
            lender="P" if d["lender"] else "M",
            period="P" if f["period"] == d["test"] else "M",
            definition="P" if s["formula"] else "M",
            threshold="P" if s["term"] else "M",
            actual="P" if match and unit else "M",
            reset=pricing,
            units="P" if unit else "M",
        )
    )
    ambiguity.append(
        dict(
            id=i,
            **{x: len({s[x] for s in cs}) for x in ("borrower", "lender", "term", "effective")},
            unsigned=sum(not s["signed"] for s in cs),
            first_wrong=cs[0]["ref"] != k["ref"],
        )
    )
    if k["actual"] == "-":
        assert not (match and unit)
        continue
    n, *parts = map(D, f["values"].values())
    for shock in [0, 48, 50] if pricing == "P" and d["pricing"]["kind"] == "floating" else [0]:
        den = sum(parts) + D(shock) * D((d["pricing"] or {}).get("average", 0)) / 10000
        a = n / den
        limit = D(k["limit"])
        op = k["op"]
        if not shock:
            assert a == D(k["actual"])

        def check(x):
            """Apply the exact boundary operator when checking development labels."""
            return {">=": x >= limit, ">": x > limit, "<=": x <= limit, "<": x < limit}[op]

        if not shock:
            assert check(a) == (k["action"] == "continue")
        boundary.append(
            dict(
                id=i,
                bp=shock,
                ratio=a,
                op=op,
                limit=limit,
                margin=(a - limit) * (1 if ">" in op else -1),
                exact_pass=check(a),
                display=round(a, 2),
                rounded_pass=check(round(a, 2)),
            )
        )
write("coverage", coverage)
write("ambiguity", ambiguity)
write("boundaries", boundary)
summary = []
for k in list(coverage[0])[1:]:
    c = Counter(r[k] for r in coverage)
    summary.append(
        dict(field=k, unavailable=c["M"] + c["C"], eligible=len(cases) - c["NA"], present=c["P"])
    )
write("counts", summary)
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#dbe2e3",
        "text.color": "#143244",
    }
)
fig, ax = plt.subplots(figsize=(7, 3.4), layout="constrained")
for j, x in enumerate(sorted(summary, key=lambda t: t["unavailable"])):
    ax.barh(x["field"].capitalize(), x["unavailable"], color="#13766d")
    ax.text(
        x["unavailable"] + 0.1, j, str(x["unavailable"]) + " / " + str(x["eligible"]), va="center"
    )
ax.set_xlim(0, 7.4)
ax.set_title("Unavailable fields  /  applicable development cases", loc="left", pad=12)
fig.savefig(out.parent / "figures/coverage.png", dpi=160)
fig, ax = plt.subplots(figsize=(7, 3.4), layout="constrained")
xs = [9 + i / 100 for i in range(91)]
ax.plot(xs, [1560 / (300 + 100 * x) for x in xs], lw=2.8, color="#13766d")
ax.axhline(1.25, ls="--", color="#ab4737")
ax.scatter([9.48], [1.25], color="#ab4737", zorder=5)
ax.annotate("9.48%  /  1.250×", (9.48, 1.25), xytext=(9.56, 1.275), arrowprops={"arrowstyle": "->"})
ax.set(xlabel="Annual loan rate (%)", ylabel="DSCR (×)")
ax.set_title("Nusantara  ·  synthetic full-year repricing", loc="left", pad=12)
fig.savefig(out.parent / "figures/sensitivity.png", dpi=160)

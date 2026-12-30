"""Recompute paired metrics offline. Serving never reads reference answers."""

import math
import csv
import json
import hashlib
from pathlib import Path
from decimal import Decimal
from statistics import mean
from credit_review.hybrid.guard import parse

DATA = Path("data/hybrid")
OUT = Path("reports/hybrid")


def load(p):
    """Read recorded observations for a retrieval experiment."""
    return json.loads(p.read_text())


def build():
    """Aggregate search quality and downstream reading outcomes separately."""
    for file, digest in load(DATA / "lock.json").items():
        if hashlib.sha256((DATA / file).read_bytes()).hexdigest() != digest:
            raise ValueError("Reference set changed")
    src = load(DATA / "sources.json")
    qs = {q["id"]: q for q in load(DATA / "queries.json")}
    gold = load(DATA / "gold.json")
    ranks = load(OUT / "ranks.json")
    choose = load(OUT / "selection.json")["method"]
    reader = load(OUT / "readers.json")
    assert gold.keys() == qs.keys() == ranks.keys()
    models = ["Qwen", "SmolLM2"]
    expected = {(i, m) for i, q in qs.items() if q["metric"] != "WAIVER" for m in models}
    assert {(x["id"], x["model"]) for x in reader} == expected and len(reader) == len(expected)
    for i in qs:
        assert len({x["digest"] for x in reader if x["id"] == i}) <= 1
    with (OUT / "guard.csv").open() as f:
        guards = {(x["id"], x["model"]): x["status"] for x in csv.DictReader(f)}
    with (OUT / "choices.csv").open() as f:
        picks = list(csv.DictReader(f))
    report = {}
    for split in ["dev", "test", *src]:
        ids = [i for i, q in qs.items() if split in (q["doc"], src[q["doc"]]["split"])]
        pos = [i for i in ids if gold[i]["page"]]
        retrieval = {}
        for method in ranks[pos[0]]["ranks"]:
            rr = []
            for i in pos:
                hits = [x["page"] for x in ranks[i]["ranks"][method]]
                assert len(set(hits)) == len(hits)
                page = gold[i]["page"]
                rr.append(hits.index(page) + 1 if page in hits else 0)
            retrieval[method] = dict(
                n=len(pos),
                top1=rr.count(1),
                hit3=sum(0 < r <= 3 for r in rr),
                mrr10=round(mean(1 / r if r else 0 for r in rr), 3),
                ndcg5=round(mean(1 / math.log2(1 + r) if 0 < r <= 5 else 0 for r in rr), 3),
            )
        readers = {}
        for model in models:
            group = [x for x in reader if x["model"] == model and x["id"] in ids]
            times = sorted(x["ms"] for x in group)
            valid = correct = controls = abstain = unsafe = matched = wrong = 0
            for x in group:
                i = x["id"]
                assert x["page"] == ranks[i]["ranks"][choose][0]["page"]
                pair = parse(x["response"])
                valid += pair is not None
                g = gold[i]
                ok = False
                if g["kind"] == "absent":
                    controls += 1
                    abstain += pair == ()
                    unsafe += bool(pair)
                else:
                    ok = x["page"] == g["page"] and pair == (g["op"], Decimal(g["value"]))
                    correct += ok
                if guards[i, model] == "phrase match":
                    matched += 1
                    wrong += not ok
            readers[model] = dict(
                n=len(times),
                valid=valid,
                targets=len(times) - controls,
                joint=correct,
                controls=controls,
                abstained=abstain,
                unsupported=unsafe,
                matches=matched,
                wrong_matches=wrong,
                p50=times[math.ceil(0.5 * len(times)) - 1],
                p95=times[math.ceil(0.95 * len(times)) - 1],
            )
        choice = {}
        for model in [*models, "Only phrases"]:
            group = [x for x in picks if x["model"] == model and x["id"] in ids]
            assert len(group) == readers["Qwen"]["n"]
            choice[model] = dict(
                joint=sum(x["joint"] == "True" for x in group),
                wrong=sum(x["wrong"] == "True" for x in group),
                controls_passed=sum(
                    x["control"] == "True" and x["status"] == "abstained" for x in group
                ),
                unsupported=sum(
                    x["control"] == "True" and x["status"] == "candidate" for x in group
                ),
            )
        report[split] = dict(retrieval=retrieval, readers=readers, selection=choice)
    return report


if __name__ == "__main__":
    results = build()
    (OUT / "scorecard.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results["test"]))

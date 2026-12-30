"""Known regressions and the recorded first-view measurements stay separate."""

from hashlib import sha256
import json
import os
import pytest
from credit_review.workflow import case, reader, sections
from credit_review.workflow.coverage import SLOTS, rerank
from credit_review.service import ROOT
from lab.provenance import matches_record


def read(folder, stem):
    return json.loads((ROOT / folder / "reliability" / (stem + ".json")).read_text())


def assert_metrics(tag, gold):
    pred = read("reports", tag)["predictions"]
    assert set(pred) == set(gold)
    for mode in ("baseline", "candidate"):
        returned = exact = positive = 0
        for c, (n, unit, *values) in gold.items():
            pair = pred[c]
            assert pair["baseline"].items() <= pair["candidate"].items()
            for k, v in zip(SLOTS, values, strict=True):
                r = pair[mode].get(k)
                positive += v is not None
                returned += r is not None
                exact += r is not None and r == [n, unit, v, 2025, "IDR"]
        metrics = read("reports", tag + "_metrics")[mode]
        assert (positive, returned, exact, returned - exact) == tuple(
            metrics[k] for k in ("positive", "filled", "hit", "wrong")
        )


def test_separation_and_scoring():
    assert len(reader.STUDY) == 19
    assert len(reader.PUBLIC) == len({m["sha256"] for m in reader.PUBLIC.values()}) == 46
    assert not set(reader.STUDY) & (set(reader.debt.SOURCES) | set(reader.finance.SOURCES))
    all_gold = {}
    for group in ("dev", "blind", "transfer", "safety"):
        gold = read("data", group)
        assert set(gold) == {c for c, m in reader.STUDY.items() if m["split"] == group}
        assert not set(gold) & set(all_gold)
        all_gold.update(gold)
        if group != "dev":
            assert_metrics(group, gold)
    assert_metrics("release", all_gold)
    digest = read("reports", "release")["parser"]
    assert matches_record(sections.__file__, digest)
    assert read("reports", "safety")["parser"] == digest
    for name in ["blind", "transfer", "safety"]:
        assert (
            sha256((ROOT / "reports/reliability" / (name + ".json")).read_bytes()).hexdigest()
            == {
                "blind": "be41f68f1f41d7377179becb4d60ed712e65d8f88c45b890f1f79b6c50dfb6d7",
                "transfer": "b3da44f7c42e9385a6c4ee6ac078fa45d3a9c2f51b0b53b29aec6fc52f177a65",
                "safety": "0fb392efb122ed85fb5df2e78a01003a0eae360f33d378824a68890e3ce2887f",
            }[name]
        )


def test_ranking_metrics():
    truth = read("data", "maturity")
    order = read("reports", "ranks")
    assert len(truth) == len(order) == 14
    for method in ("lexical", "hybrid"):
        scores = read("reports", "retrieval_metrics")[method]
        assert scores["queries"] == sum(x is not None for x in truth.values())
        for n in (1, 3):
            assert (
                sum(v in order[c][method][:n] for c, v in truth.items() if v)
                == scores["hits" + str(n)]
            )
        assert all(sorted(x["lexical"]) == sorted(x["hybrid"]) for x in order.values())


@pytest.mark.parametrize(
    "text",
    [
        "bank",
        "utang bank dan lembaga pembiayaan",
        "pinjaman jangka pendek",
        "utang bank jangka panjang",
        "utang bank dan pinjaman lainnya",
    ],
)
def test_no_unscoped_bank_fill(text):
    assert sections.extra_key(text, "cur", "") is None
    assert sections.extra_key(text, "long", "") is None


def test_ambiguous_evidence():
    anchors = [[380, 20, 420, 30], [580, 20, 620, 30]]
    row = [[390, 30, 440, 40, "12.000"], [600, 30, 640, 40, "15.000"]]
    assert sections.paired(row, anchors)
    assert not sections.paired(row[:1], anchors)
    assert not sections.paired(row + [[680, 30, 740, 40, "5.000"]], anchors)
    assert not sections.paired(row + [[370, 30, 375, 40, "("]], anchors)
    assert not sections.paired(row, anchors[::-1])
    with pytest.raises(ValueError):
        sections.supplement(b"changed", "bad", {})
    with pytest.raises(ValueError):
        rerank(dict(notes=dict(notes=[])), None)


@pytest.mark.skipif(os.getenv("CHECK_VISION") != "1", reason="verified local filings required")
@pytest.mark.parametrize("code", sorted(reader.STUDY))
def test_live_review(code):
    s = case.new(code)
    c = s["case"]
    d = c["debt"]
    assert d["coverage"]["complete_schedule"] is False
    got = {
        k: [
            r["page"],
            d["report"]["scale"],
            r["value"],
            d["report"]["year"],
            d["report"]["currency"],
        ]
        for k, r in d["coverage"]["found"].items()
    }
    assert got == read("reports", "release")["predictions"][code]["candidate"]
    if got:
        key = next(iter(got))
        assert len(reader.preview(c, "D." + key)) == 2
    s.update(
        visit=["Overview", "Financials", "Terms", "Scenario"],
        reviewed=True,
        lookup=reader.passages(code),
    )
    memo, raw = case.package(s)
    assert "Contract test withheld" in memo and json.loads(raw)["approval"] is False
    if not c["scale"]:
        assert json.loads(raw)["scenario"] is None
    s["ranking"] = dict(code="OTHER", sha256=c["source"]["sha256"])
    with pytest.raises(ValueError, match="Mixed case"):
        case.validate(s)
    s.pop("ranking")
    d["coverage"]["complete_schedule"] = True
    with pytest.raises(ValueError, match="carrying"):
        case.validate(s)

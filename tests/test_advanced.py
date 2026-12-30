"""Independent reference checks and live public-source regression when assets exist."""

from decimal import Decimal
from lab.provenance import matches_record
import json
import os
import pytest

from credit_review.advanced.bands import confirmed
from credit_review.advanced.guarded import read_page, amount, choose
from credit_review.advanced.review import (
    combine,
    read,
    ROOT,
    SCOPES,
    SOURCES,
    TASKS,
    path_for,
    statement,
)

OUT = ROOT / "reports/advanced"


@pytest.mark.parametrize("stage", ["plan", "freeze", "lock", "extra_lock"])
def test_frozen(stage):
    for name, digest in read(stage)["files"].items():
        assert matches_record(ROOT / name, digest)


def test_disjoint_documents_and_answers():
    assert len(SOURCES) == len(SCOPES) == len({m["sha256"] for m in SOURCES.values()}) == 12
    assert sum(len(read(split)) for split in ("dev", "blind", "transfer")) == 12
    for q in TASKS.values():
        assert not {"page", "op", "value", "bank_page", "answer"}.intersection(q)
    for name in ["dev", "blind", "transfer"]:
        for k, g in read(name + "_gold").items():
            assert k in read(name)
            for i in range(2):
                a, b, c = (Decimal(g[f]["values"][i]) for f in ("TA", "TL", "EQ"))
                assert a == b + c


@pytest.mark.parametrize(
    "value,expected",
    [
        ("1.330.991", "1330991"),
        ("1,330,991", "1330991"),
        ("10.322,91", "10322.91"),
        ("1.020,2", None),
        ("1.000-000", None),
        ("1.002.20", None),
        ("-122.000", None),
        ("(122.000)", None),
        ("2.547×", None),
    ],
)
def test_amount(value, expected):
    assert amount(value) == expected


def row(label):
    return [
        [100, 300, 290, 310, label],
        [425, 300, 480, 310, "76.000"],
        [528, 300, 590, 310, "52.000"],
    ]


def test_liabilities_continuation():
    for extra, expected in [("jangka pendek", ["CL"]), ("jangka panjang", []), ("other", ["TL"])]:
        obs = dict(native=row("Jumlah liabilitas") + [[100, 314, 220, 324, extra]], regions=[])
        assert list(read_page(obs, "native")) == expected


def test_three_periods():
    obs = dict(native=row("Jumlah aset") + [[650, 300, 715, 310, "24.000"]], regions=[])
    assert not read_page(obs, "native")


def test_disagreement_blocks_values():
    grid = [dict(kind="table column", score=0.95, bounds=[x, 200, x + 89, 440]) for x in [410, 520]]
    grid.append(dict(kind="table row", score=0.94, bounds=[100, 290, 870, 315]))
    a, b = row("Total aset"), row("Total aset")
    obs = dict(native=a, regions=grid, second=dict(words=b))
    assert choose(obs)["TA"]["agreement"]
    b[2][-1] = "32.000"
    assert not choose(obs)


def test_repeat_reads_reject_unconfirmed_pairs():
    first = ["12.000", "13.000"]
    second = ["12.000", "31.000"]
    assert not confirmed({"EQ": dict(votes=[first, second, ["21.000", "13.000"]])})
    assert confirmed({"EQ": dict(votes=[first, second, first])})["EQ"]["values"] == [
        "12000",
        "13000",
    ]
    assert not confirmed({"EQ": dict(votes=[["-12.000", "12.000"]] * 3)})


def test_balance_and_coverage_are_distinct():
    rows = {
        k: dict(values=[x, x])
        for k, x in zip(("TA", "TL", "EQ", "CA", "CL"), ("20", "10", "10", "8", "4"))
    }
    assert combine({1: rows})[2] == ["2.000", "2.000"]
    assert combine({1: rows, 2: {"CL": rows["CL"]}})[2] == []
    rows["CL"]["values"][0] = "0"
    assert combine({1: rows})[2] == []
    rows["TL"]["values"][0] = "8"
    assert combine({1: rows})[1:] == ("mismatch", [])


def test_blind_score_contract():
    scores = json.loads((OUT / "scorecard.json").read_text())["blind"]
    assert scores["statement"]["routed"]["wrong"] == 1
    assert scores["statement"]["routed"]["exact"] == 17
    assert scores["loans"]["legacy"] == scores["loans"]["scoped"]


@pytest.mark.parametrize("code", list(SCOPES))
def test_live_statement(code):
    if os.getenv("CHECK_VISION") != "1":
        pytest.skip("Optional fresh vision inference")
    r = statement(code)
    gold = read(
        {"development": "dev"}.get(SOURCES[code]["split"], SOURCES[code]["split"]) + "_gold"
    )[code]
    assert len(r["evidence"]) == {"TSPC": 4, "OMRE": 0}.get(code, 5)
    for f, x in r["evidence"].items():
        assert x["page"] == gold[f]["page"]
        assert list(map(Decimal, x["values"])) == list(map(Decimal, gold[f]["values"]))
    assert bool(r["ratios"]) == (len(r["evidence"]) == 5)


@pytest.mark.parametrize("code", sorted({v["doc"] for v in TASKS.values()}))
def test_loan_reader_on_local_pdf(code):
    if not path_for(code).exists():
        pytest.skip("Optional filing")
    from credit_review.advanced.facility import indexes, enhanced
    from credit_review.layout.reader import evaluate

    records = {
        r["id"]: r
        for split in ["dev", "blind"]
        for r in json.loads((OUT / (split + "_terms.json")).read_text())
        if r["method"] == "scoped"
    }
    qs = [q for q in TASKS.values() if q["doc"] == code]
    idx = indexes(path_for(code), SOURCES[code], qs)
    for q in qs:
        r = records[q["id"]]
        result = evaluate(enhanced(idx, q), q, lambda *_: (r["raw"], r["ms"]))
        assert result["status"] == r["status"]
        x = result["proposal"]
        if x:
            assert x["bank"]["page"] == r["selected"]["bank_page"]
            assert all(x[k] == r["selected"][k] for k in ["page", "bounds", "op", "value"])
            if q["facility"]:
                assert x["facility"]["intro"]["reference"] == r["selected"]["agreement"]

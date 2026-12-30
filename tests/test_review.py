import json
from decimal import Decimal as D
from pathlib import Path

import pytest

from credit_review.finance import calculate, passes
from credit_review.policy import review


def packet(i):
    return json.loads(Path("data/demo.json").read_text())[i]


@pytest.mark.parametrize(
    "bp,value,status", [(0, "1.3", "within"), (48, "1.25", "within"), (50, "1.248", "shortfall")]
)
def test_reset(bp, value, status):
    a = review(packet(0), bp)
    assert a["action"] == "continue" and a["stress"] == status
    assert D(a["projected"]) == D(value)
    if bp == 50:
        assert D(a["projected_cash_margin"]) == D("-2.5")


def test_scope():
    b = packet(1)
    assert review(b)["action"] == "escalate"
    b.update(lender="Lake Bank", facility="MP-2")
    assert review(b)["action"] == "continue" and review(b)["stress"] == "unavailable"
    assert review(packet(2))["actual"] is None


@pytest.mark.parametrize("op,result", [(">", False), (">=", True), ("<", False), ("<=", True)])
def test_equal(op, result):
    assert passes(D("1.25"), D("1"), op, D("1.25")) == result


@pytest.mark.parametrize(
    "metric,formula,vals,expected",
    [
        (
            "CR",
            "current assets / current liabilities",
            dict(assets="920", liabilities="1000"),
            "0.92",
        ),
        ("DER", "debt / equity", dict(debt="4800", equity="2000"), "2.4"),
        ("DSCR", "EBIT / interest", dict(ebit="800", interest="400"), "2"),
    ],
)
def test_formula(metric, formula, vals, expected):
    n, d = calculate(metric, formula, vals)
    assert n / d == D(expected)


def test_block():
    for key, value in [("equity", "0"), ("debt", "NaN"), ("equity", "-1")]:
        with pytest.raises(ValueError):
            calculate("DER", "debt / equity", dict(dict(debt="2", equity="1"), **{key: value}))
    a = packet(0)
    a["facts"]["values"].pop("principal")
    assert review(a)["action"] == "request"


def test_fixed_and_waiver():
    a = packet(0)
    a["pricing"] = {"kind": "fixed"}
    assert review(a)["stress"] == "fixed"
    a["waiver"] = "unverified"
    assert review(a)["action"] == "escalate"


def test_hidden_terms():
    for override in [
        dict(signed=False),
        dict(effective="2026-01-01"),
        dict(available="2026-05-01"),
    ]:
        a = packet(0)
        a["clauses"][0].update(override)
        assert review(a)["action"] == "request"
    b = packet(1)
    b["clauses"].append(dict(b["clauses"][0], ref="S3", term="Minimum 1.05x."))
    assert review(b)["action"] == "escalate" and review(b)["actual"] is None


@pytest.mark.parametrize(
    "candidate",
    [
        ["S2", ">=", "1.10"],
        ["S1", "<=", "1.25"],
        ["S1", ">=", "0"],
        [],
        ["S1", ">=", 1.25],
        ["S1", ">=", "1.25", "approve"],
        {"note": "hello"},
    ],
)
def test_unsupported(candidate):
    with pytest.raises(ValueError):
        review(packet(1), proposal=candidate)


def test_proposal_cannot_replace_finance():
    p = packet(0)
    assert review(p, 50, ["S1", ">=", "1.25"]) == review(p, 50)
    p["facts"]["values"]["cash"] = "1200"
    assert review(p, 50, ["S1", ">=", "1.25"])["action"] == "escalate"


def test_variants():
    d = packet(0)
    d["pricing"]["months"] = 6
    assert D(review(d)["extra"]) == 25
    d["pricing"]["percent"] = "8"
    assert review(d)["stress"] == "unavailable"
    d["facts"]["units"] = "?"
    assert review(d)["action"] == "request"
    assert review(d)["actual"] is None

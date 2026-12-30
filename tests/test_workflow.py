"""Integration contracts for synthetic demos and the combined public reader."""

from hashlib import sha256
import json
import os
import pytest
from credit_review.workflow import case as flow, reader
from credit_review.service import ROOT

VISITS = ["Overview", "Financials", "Terms", "Scenario"]


@pytest.mark.parametrize(
    "key,action",
    [("ND-1", "continue"), ("MP-1", "escalate"), ("MP-2", "continue"), ("SC-1", "request")],
)
def test_export_scope_and_review_reset(key, action):
    s = flow.new(key)
    with pytest.raises(ValueError, match="Visit"):
        flow.package(s)
    s.update(visit=VISITS)
    with pytest.raises(ValueError, match="Confirm"):
        flow.package(s)
    s["reviewed"] = True
    text, js = flow.package(s)
    record = json.loads(js)
    assert record["file"] == key and record["action"] == action
    assert not record["approval"] and record["memo_sha256"] == sha256(text.encode()).hexdigest()
    assert "Ignore conditions" not in text
    flow.change(s, comment="Confirm pricing")
    assert not s["reviewed"]


def test_model_fallback_does_not_authorize_or_change_assessment():
    s = flow.new("MP-1")
    for trace in (dict(error="Worker unavailable"), dict(response='["S2",">=","1.1"]')):
        flow.change(s, trace=trace)
        assert flow.contract(s)["fallback"]
        assert flow.followup(s)[0] == "escalate"


def test_boundary():
    s = flow.new("ND-1")
    s.update(reviewed=True)
    assert flow.contract(s)["result"]["stress"] == "shortfall"
    flow.change(s, bp=48)
    r = flow.contract(s)["result"]
    assert not s["reviewed"] and r["projected"] == "1.25" and r["action"] == "continue"


def test_hold_conflict():
    a = dict(
        fields=dict(x=dict(page=2, values=["123", "45"])),
        basis=dict(years=[2025, 2024], scale=1000000, currency="IDR"),
    )
    b = dict(fields=dict(x=dict(page=2, value=123)), year=2025, currency="IDR", scale=1000000)
    assert reader.align(a, b) == 1000000
    for replacement in [
        dict(year=2024),
        dict(scale=1000),
        dict(currency="USD"),
        dict(fields=dict(x=dict(page=1, value=123))),
        dict(fields=dict(x=dict(page=2, value=-123))),
    ]:
        with pytest.raises(ValueError):
            reader.align(a, dict(b, **replacement))


def test_pilot():
    rows = json.loads((ROOT / "reports/workflow/pilot.json").read_text())
    assert len(rows) == 27
    assert {r["code"] for r in rows} == set(reader.PUBLIC) - set(reader.STUDY)
    assert sum(bool(r["financial"] and r["debt"]) for r in rows) == 23
    assert sum(r["shared"] for r in rows) == 37 and all(not r["mismatch"] for r in rows)


@pytest.mark.skipif(os.getenv("CHECK_VISION") != "1", reason="requires verified local PDFs")
@pytest.mark.parametrize("code", sorted(set(reader.PUBLIC) - set(reader.STUDY)))
def test_combined_filing(code):
    s = flow.new(code)
    case = s["case"]
    rows = reader.evidence(case)
    s.update(visit=VISITS, reviewed=True, lookup=reader.passages(code))
    memo, js = flow.package(s)
    record = json.loads(js)
    assert record["action"] == "request" and not record["unverified_search"]["binding"]
    assert "Contract test withheld" in memo
    if rows:
        assert len(reader.preview(case, next(iter(rows)))) == 2
        assert record["scenario"]["calculator"]["dscr"] is None
    else:
        assert code == "ULTJ" and record["scenario"] is None
    if code == "TLKM":
        assert record["scenario"]["reported_split"]["full_repricing"] == "375.04"
        flow.change(s, inputs={"debt": "80", "floating": "90"})
        with pytest.raises(ValueError, match="Floating exposure"):
            flow.validate(s)
    s["lookup"]["code"] = "wrong"
    with pytest.raises(ValueError, match="Mixed case"):
        flow.validate(s)

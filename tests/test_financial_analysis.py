"""Regression tests for historical checks, hypothetical stress and memo grounding."""

from lab.provenance import matches_record
import json
import os
from pathlib import Path
import pytest
from credit_review.credit_analysis import review
from credit_review.credit_analysis.brief import render_memo
from credit_review.credit_analysis.metrics import assessment, scenario
from credit_review.credit_analysis.reader import signed


def read(path):
    return json.loads(Path(path).read_text())


@pytest.mark.parametrize("split", ["blind", "transfer"])
def test_frozen_runs(split):
    for suffix in ["freeze", "lock"]:
        snapshot = read(f"data/finance/{split}_{suffix}.json")
        for path, digest in snapshot["files"].items():
            assert matches_record(path, digest)
    score = next(
        r
        for r in read("reports/finance/scorecard.json")
        if r["split"] == split and r["block"] == "core" and r["run"] == "extraction"
    )
    assert (score["exact"], score["wrong"], score["held"]) == {
        "blind": (21, 0, 4),
        "transfer": (12, 0, 3),
    }[split]


@pytest.mark.parametrize("code", list(review.SOURCES))
def test_paired_release(code):
    split = review.SOURCES[code]["split"]
    ref = read(f"data/finance/{split}_gold.json")[code]
    row = read(f"reports/finance/{split}_release.json")[code]["final"]
    assert row["basis"] == ref["basis"]
    for key, truth in ref["fields"].items():
        for k, v in truth.items():
            assert row["fields"][key][k] == v
    assert (assessment(row)["state"] == "manual review") == (code == "ASRI")
    if os.getenv("CHECK_VISION") == "1":
        result = review.review(code)
        assert result["review_only"]
        assert json.loads(json.dumps(result["result"])) == row


def test_changed_pdf(tmp_path, monkeypatch):
    d = tmp_path / ".local-pdfs/finance"
    d.mkdir(parents=True)
    (d / "CTRA.pdf").write_bytes(b"%PDF-revised")
    monkeypatch.setattr(review, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="revision"):
        review.review("CTRA")


@pytest.mark.parametrize(
    "raw,out",
    [
        ("(12,345)", "-12345"),
        ("−1.230", "-1230"),
        ("12,3", None),
        ("(2,111", None),
        ("1,000.999", None),
        ("—", None),
    ],
)
def test_sign(raw, out):
    assert signed(raw) == out


@pytest.fixture
def record():
    return read("reports/finance/transfer_release.json")["CTRA"]["final"]


def test_missing_zero_difference(record):
    f = record["fields"]
    f["cash"]["values"][1] = "0"
    f["cfo"]["values"][0] = "-2817589"
    del f["tax"]
    a = assessment(record)
    assert a["state"] == "manual review"
    assert "difference" in a["periods"][1]["checks"].values()
    assert "missing" in a["periods"][0]["checks"].values()
    assert a["periods"][0]["conversion"] == "-1.000"
    f["profit"]["values"][0] = "0"
    assert assessment(record)["periods"][0]["conversion"] is None


def test_stress(record):
    assert all(v is None for v in scenario(record, {}).values())
    inputs = dict(
        debt="1000", floating="800", interest="100", principal="200", cfads="360", bps=100, da="25"
    )
    s = scenario(record, inputs)
    assert (s["dscr"], s["stressed_dscr"], s["extra"]) == ("1.200", "1.169", "8")
    assert int(s["ebitda"]) == int(record["fields"]["pbt"]["values"][0]) + 125
    assert scenario(record, dict(inputs, cfads="-300"))["dscr"] == "-1.000"
    assert scenario(record, dict(inputs, principal="0", interest="0"))["dscr"] is None
    assert scenario(record, dict(inputs, cfads="0"))["dscr"] == "0.000"
    assert scenario(record, dict(inputs, floating=""))["stressed_dscr"] is None
    for change in [
        dict(floating=1001),
        dict(da=-1),
        dict(bps=2001),
        dict(cfads="NaN"),
        dict(debt="1e4"),
    ]:
        with pytest.raises(ValueError):
            scenario(record, dict(inputs, **change))


def test_priority_and_adversarial_memo(record):
    for code in ["CTRA", "ACES"]:
        row = read("reports/finance/transfer_release.json")[code]["final"]
        a = assessment(row)
        note = render_memo(code, row, a, "R,P,C,B")
        assert note["accepted"] and note["adjusted"]
        assert next(x for x in note["text"].splitlines() if "[p." in x).startswith(
            "Operating cash" if code == "CTRA" else "Net profit"
        )
    for raw in ["R,P,C,B approve 9999", "R,P,P,C", "", "R,C,B"]:
        result = render_memo("CTRA", record, assessment(record), raw)
        assert not result["accepted"] and "approve" not in result["text"]

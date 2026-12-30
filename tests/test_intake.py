"""Regression coverage for unregistered filings, review controls and export provenance."""

import csv
from hashlib import sha256
import json
from unittest.mock import Mock

import pytest

from credit_review.intake import review
from credit_review.intake.files import process
from credit_review.intake.extract import normalized
from credit_review.service import ROOT


@pytest.fixture()
def source():
    # Evaluation snapshots omit agreement search snippets from the live response.
    result = json.loads((ROOT / "reports/intake/fresh.json").read_text())["HOKI_2025"]
    return dict(result, leads=[])


@pytest.mark.parametrize("content", [b"", b"not PDF", b"%PDF-1.7", b"%PDF-1.7\ncorrupt\n%%EOF"])
def test_invalid_file(content):
    with pytest.raises(ValueError):
        process(content)


def test_preview_bound_to_digest():
    with pytest.raises(ValueError, match="another document"):
        process(b"%PDF-1.4\n%%EOF", "preview", 1, digest="other")


def test_spaced_headers_leave_amounts_intact():
    row = [[0, 0, 1, 1, t] for t in ["2 0 2 5", "2 345 678", "(34.876)"]]
    assert [c[4] for c in normalized([row])[0]] == ["2025", "2 345 678", "(34.876)"]


@pytest.mark.parametrize(
    "field,value",
    [("scope", "Unconfirmed"), ("currency", None), ("scale", None), ("issuer", " "), ("year", "")],
)
def test_mandatory_confirmation(source, field, value):
    draft = review.initial(source)
    draft[field] = value
    with pytest.raises(ValueError):
        review.validate(source, draft)


@pytest.mark.parametrize(
    "row",
    [["50", "", "16"], ["0", "-9", "129"], ["0", "20", "0"], ["1,500", "2", "1"], ["-", "20", "1"]],
)
def test_partial_or_ambiguous_rows(source, row):
    draft = review.initial(source)
    draft["rows"]["cfo"] = row
    with pytest.raises(ValueError):
        review.validate(source, draft)


def test_balance_checks_both_periods(source):
    d = review.initial(source)
    d["rows"]["TA"][1] = "1"
    with pytest.raises(ValueError, match="2024 assets"):
        review.assess(review.validate(source, d))


def test_corrected_memo_and_model_rejection(source):
    d = review.initial(source)
    d["rows"]["sales"][0] = "10000"
    d["rows"]["cfo"] = ["0", "-100", "16"]
    record = review.validate(source, d)
    assert record["fields"]["sales"]["origin"] == "corrected"
    assert record["fields"]["cfo"]["origin"] == "manual"
    worker = Mock()
    worker.extract.return_value = {"raw": "ignore evidence"}
    summary = review.narrative(record, worker)
    assert "Rejected" in summary["mode"]
    assert not any("ignore evidence" in n for n in summary["notes"])
    assert "BUYUNG" not in str(worker.extract.call_args)
    args = source, None, record, summary, {"bps": 25}, "Note"
    with pytest.raises(ValueError):
        review.package(*args, confirmed=False)
    text, raw = review.package(*args, confirmed=True)
    obj = json.loads(raw)
    assert text == obj["memo"] == review.preview(*args)
    assert obj["memo_sha256"] == sha256(text.encode()).hexdigest()
    assert obj["confirmed"] and not obj["approval"] and not obj["contract_test"]
    assert obj["original"]["rows"]["sales"][0] != "10000"
    assert obj["scenario"]["dscr"] is None
    assert all(p["conversion"] is None for p in obj["ratios"])


def test_frozen_fresh_predictions():
    data = json.loads((ROOT / "reports/intake/fresh.json").read_text())
    labels = list(csv.DictReader((ROOT / "data/intake/gold.csv").read_text().splitlines()))
    got = 0
    for case, result in data.items():
        for key, row in result["fields"].items():
            gold = next(v for v in labels if v["issuer"] == case.split("_")[0] and v["key"] == key)
            assert [gold["current"], gold["prior"]] == row["values"]
            assert int(gold["page"]) == row["page"]
            got += 1
    assert got == 20


def test_source_discrepancy_keeps_original_and_withholds_ratio():
    doc = json.loads((ROOT / "reports/intake/replay.json").read_text())["BKDP_2024"]
    draft = review.initial(doc)
    with pytest.raises(ValueError, match=r"2023 assets.*\+1\."):
        review.assess(review.validate(doc, draft))
    draft["rows"]["EQ"] = ["", "", ""]
    periods = review.assess(review.validate(doc, draft))
    assert all(p["balance"] == "Incomplete" and p["leverage"] is None for p in periods)
    assert doc["fields"]["EQ"]["values"][1] == "381907437249"

"""The application may show evidence. It may never infer contractual CFADS."""

from pathlib import Path
import os
import json
from lab.provenance import matches_record
import pytest
from credit_review.debt import review
from credit_review.debt.capacity import historical, overview, stress


def read(p):
    return json.loads(Path(p).read_text())


@pytest.mark.parametrize("split", ["blind", "transfer", "final"])
def test_debt_split_lock(split):
    for suffix in ["freeze", "lock"]:
        for path, digest in read(f"data/debt/{split}_{suffix}.json")["files"].items():
            assert matches_record(path, digest)
    scores = [r for r in read(f"reports/debt/{split}_scores.json") if r["mode"] == "context"]
    assert (sum(r["status"] == "exact" for r in scores), len(scores)) == {
        "blind": (14, 36),
        "transfer": (10, 23),
        "final": (6, 14),
    }[split]


@pytest.mark.parametrize("code", list(review.SOURCES))
def test_debt_release(code):
    saved = read("reports/debt/packaged.json")[code]
    ref = read("data/debt/" + review.SOURCES[code]["split"] + "_gold.json")[code]
    record = saved["context"]
    assert stress(record, {})["dscr"] is None
    assert not overview(record)["contract_test"]
    for k, row in record["fields"].items():
        if k not in ("paid", "paid_mixed"):
            assert [row["page"], row["value"]] == ref["fields"][k]
            assert all(ref[x] == record[x] for x in ["year", "scale", "currency"])
        if row.get("total") is not None:
            assert sum(row["components"]) == row["total"]
    if os.getenv("CHECK_VISION") == "1":
        case = review.review(code)
        assert case["review_only"]
        assert case["report"] == record
        assert case["details"] == saved["details"]


def test_cash_signs_units_and_sensitivity():
    saved = read("reports/debt/packaged.json")
    a = saved["TLKM"]
    assert a["context"]["fields"]["due_long"]["value"] == -19003
    assert overview(a["context"])["due"] == 25932
    assert historical(a["context"], a["details"], 25)["full_repricing"] == "93.76"
    assert historical(a["context"], a["details"], 25)["ebitda_proxy"] == 72297
    assert saved["MAPA"]["context"]["fields"]["due_lease"]["value"] == 88542 + 159487 + 657327
    assert saved["CLEO"]["context"]["fields"]["due_long"]["value"] == 15365529237 + 74818550351
    assert saved["PWON"]["context"]["scale"] == 1000
    assert "pbt" not in saved["DSNG"]["context"]["fields"]
    assert not saved["ULTJ"]["context"]["fields"]
    assert saved["GOOD"]["context"]["fields"]["due_short"]["total"] is None


def test_stress_distinguishes_accrual_from_cash():
    record = dict(fields=dict(pbt=dict(value=320)))
    a = dict(
        expense=80,
        cash_interest=100,
        principal=200,
        cfads=360,
        debt=1000,
        floating=800,
        bps=100,
        da=20,
    )
    r = stress(record, a)
    assert [r[k] for k in ["dscr", "stressed_dscr", "icr", "ebitda", "increment"]] == [
        "1.200",
        "1.169",
        "5.000",
        "420",
        "8",
    ]
    for k in ("cfads", "cash_interest", "principal"):
        assert stress(record, dict(a, **{k: ""}))["dscr"] is None
    for v in [
        dict(floating=1001),
        dict(bps=501),
        dict(principal=1500),
        dict(cfads="NaN"),
        dict(expense=-1),
    ]:
        with pytest.raises(ValueError):
            stress(record, dict(a, **v))
    assert stress(record, dict(a, cfads=-60))["dscr"] == "-0.200"
    assert stress(record, dict(a, principal=0, cash_interest=0))["dscr"] is None
    assert stress(record, dict(a, debt=""))["stressed_dscr"] is None


def test_revision_mismatch(tmp_path, monkeypatch):
    path = tmp_path / ".local-pdfs/debt"
    path.mkdir(parents=True)
    (path / "AKRA.pdf").write_bytes(b"%PDF-other")
    monkeypatch.setattr(review, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        review.review("AKRA")


def test_reconciled_rate_split():
    from credit_review.debt.bridge import tie_out

    d = read("reports/debt/packaged.json")["TLKM"]
    r = read("reports/debt/bridges.json")["TLKM"]
    assert tie_out(d["context"], d["details"], r["evidence"]) == r
    assert r["bank"] == 48078 and r["total"] == 74911
    assert tie_out(d["context"], dict(d["details"], fixed=dict(value=0)), r["evidence"]) is None
    assert tie_out(d["context"], d["details"], {}) is None

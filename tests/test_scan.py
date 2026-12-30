"""Freeze integrity, pair-level safety and recognition parity on the original scans."""

from lab.provenance import matches_record
import json
import os
import pytest
from credit_review.scan.amounts import amount, parse
from credit_review.scan.review import ROOT, TASKS, DATA, MODES, decide, evidence, prepare, recognize
from credit_review.scan.routing import route

OUT = ROOT / "reports/scan"


def read(f):
    return json.loads(f.read_text())


@pytest.mark.parametrize(
    "text,want",
    [
        ("(1.234.567,20)", "-1234567.2"),
        ("1.000,00", "1000"),
        ("-1.200", "-1200"),
        ("0", "0"),
        ("—", "dash"),
        ("-", "dash"),
        ("", None),
        ("I.000", None),
        ("1,000.00", None),
        ("2.00", None),
        ("123)", None),
        ("(321", None),
        ("1 23", None),
        ("1.2.345", None),
        ("Rp 3", None),
        ("1,123", None),
    ],
)
def test_amount(text, want):
    assert amount(text) == want


def records(a, b, c=None):
    return [
        dict(id="sample", reader=name, raw=raw)
        for name, raw in zip(["PaddleOCR", "Tesseract", "Qwen3-VL"], [a, b, c])
        if raw is not None
    ]


def test_agreement_is_ordered_and_atomic():
    assert decide(records("2|3", "3|2", "2|2")) is None
    assert decide(records("1|2", "1|", "|2")) is None
    assert decide(records("1|2", "2|1", "2|1")) == ["2", "1"]
    assert decide(records("1|2", "1|2", "(1)|2")) == ["1", "2"]
    assert decide(records("-|-", "?|?", "1234567890|1234567890")) is None
    assert decide(records("-|0", "0|0")) is None
    rows = records("1|2", "1|2")
    rows[0]["id"] = "other"
    with pytest.raises(ValueError):
        decide(rows)
    with pytest.raises(ValueError):
        decide(rows[1:] * 2)
    assert parse("1|2|3") == (None, None)


def test_holdout_integrity():
    for f in ["plan", "freeze", "lock"]:
        for name, digest in read(DATA / (f + ".json"))["files"].items():
            assert matches_record(ROOT / name, digest)
    freeze = read(DATA / "freeze.json")
    assert freeze["gate"] == 2 and MODES == {k: [v] for k, v in freeze["modes"].items()}
    assert len(TASKS) == 40
    assert {t["doc"] for t in read(DATA / "dev.json")}.isdisjoint(
        t["doc"] for t in read(DATA / "blind.json")
    )


@pytest.mark.parametrize("split", ["dev", "blind"])
def test_conditional_equals_full(split):
    gold = read(DATA / (split + "_gold.json"))
    ocr = read(OUT / (split + "_ocr.json"))
    vision = read(OUT / (split + "_vision.json"))["records"]
    assert len(vision) == len(gold)
    calls = correct = wrong = 0
    for v in vision:
        rows = [r for r in ocr if r["id"] == v["id"] and r["mode"] in MODES[r["reader"]]]
        needed = route(rows) == "vision"
        calls += needed
        pair = decide(rows + [v] if needed else rows)
        assert pair == decide(rows + [v])
        if pair:
            ok = pair == list(map(amount, gold[v["id"]]))
            correct += ok
            wrong += not ok
    assert (calls, correct, wrong) == ((5, 22, 0) if split == "blind" else (4, 13, 0))


@pytest.mark.parametrize("code", sorted({t["doc"] for t in TASKS.values()}))
def test_live_ocr(code):
    if os.getenv("CHECK_VISION") != "1":
        pytest.skip("Optional local models")
    split = "dev" if code in {"BOGOR", "TBN"} else "blind"
    expected = {
        (r["id"], r["reader"]): r["raw"]
        for r in read(OUT / (split + "_ocr.json"))
        if r["mode"] in MODES[r["reader"]] and r["id"].startswith(code + "-")
    }
    items = ((k, evidence(k)[0]) for k, t in TASKS.items() if t["doc"] == code)
    actual = {(r["id"], r["reader"]): r["raw"] for r in recognize(ROOT, items, prepare, MODES)}
    assert actual == expected


@pytest.mark.parametrize("code", ["LAM", "PWK", "BOM"])
def test_crossfoot(code):
    from credit_review.scan.reconcile import reconcile, required

    gold = read(DATA / "blind_gold.json")
    pairs = {k: list(map(amount, gold[k])) for k in required(code)}
    assert reconcile(code, pairs)["status"] == "balanced"
    key = required(code)[0]
    pairs[key][1] = "0"
    assert reconcile(code, pairs)["status"] == "difference"
    pairs[key][0] = "dash"
    assert reconcile(code, pairs) == dict(status="held", missing=[key])

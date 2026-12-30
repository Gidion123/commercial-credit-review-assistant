"""Regressions for full-document retrieval, numeric provenance and release controls."""

import json
from lab.provenance import matches_record
import os
import pytest
from credit_review.auto.decode import assemble, header, number
from credit_review.auto.review import ROOT, SOURCES, analyze, content
from credit_review.auto.pages import inventory
from credit_review.auto.search import choose

DATA = ROOT / "data/auto"
OUT = ROOT / "reports/auto"


def read(p):
    return json.loads(p.read_text())


def test_frozen_inputs():
    for name in ("freeze", "lock", "fresh_freeze", "fresh_lock"):
        for f, digest in read(DATA / (name + ".json"))["files"].items():
            assert matches_record(ROOT / f, digest)
    assert len({q["sha256"] for q in SOURCES.values()}) == len(SOURCES) == 14
    assert not any(
        set(q) & {"fields", "dates", "scale", "currency", "boxes", "selected"}
        for q in SOURCES.values()
    )


@pytest.mark.parametrize(
    "file,targets,correct,held,eligible",
    [("scorecard", 16, 24, 6, 3), ("fresh_scorecard", 10, 20, 0, 4)],
)
def test_first_runs(file, targets, correct, held, eligible):
    rows = [x for x in read(OUT / (file + ".json"))["summary"] if x["mode"] == "result"]
    assert sum(x["hybrid_tp"] for x in rows) == targets
    assert not any(x["hybrid_fp"] or x["wrong"] for x in rows)
    assert sum(x["correct"] for x in rows) == correct
    assert sum(x["held"] for x in rows) == held
    assert sum(x["complete"] for x in rows) == eligible


def test_no_results_or_wrong_file():
    assert not assemble({})["ratios"]
    with pytest.raises(ValueError):
        inventory(b"not a report", "bad", None)
    with pytest.raises(ValueError):
        choose([], [0.1])
    assert choose([], [])["hybrid"] == []


@pytest.mark.parametrize(
    "raw", ["1,23,456", "(123,456)", "1.999,000", "–", "2025/26", "1,2", "123x45"]
)
def test_reject_malformed(raw):
    assert number(raw) is None


def sample():
    def box(x, y, text):
        return [x, y, x + 75, y + 9, text]

    cells = [
        box(50, 65, "Consolidated statement of financial position"),
        box(50, 90, "In millions of Rupiah"),
        box(390, 170, "31 December 2025"),
        box(570, 170, "31 December 2024"),
    ]
    for i, (name, value) in enumerate(
        [
            ("total current assets", "4,000"),
            ("total assets", "9,000"),
            ("total current liabilities", "2,000"),
            ("total liabilities", "5,000"),
            ("total equity", "4,000"),
        ]
    ):
        y = 330 + i * 45
        cells.extend([box(80, y, name), box(390, y, value), box(570, y, value)])
    return cells


def test_balance_gate_and_ambiguity():
    page = sample()
    assert assemble({1: page})["ratios"] == ["2.000", "2.000"]
    assert not assemble({1: page, 2: page})["ratios"]
    page[-1][-1] = "4,001"
    assert not assemble({1: page})["ratios"]
    page = sample()
    page[0][-1] = "Statement of financial position"
    assert not assemble({1: page})["ratios"]
    assert (
        header([page[:1], page[1:2], page[2:4] + [[700, 170, 750, 179, "31 December 2023"]]])
        is None
    )


@pytest.mark.parametrize("code", sorted(SOURCES))
def test_released_rows(code):
    split = SOURCES[code]["split"]
    key = read(DATA / (split + "_gold.json"))[code]
    rows = read(OUT / (split + ("_rows.json" if split == "fresh" else "_revised.json")))[code][
        "result"
    ]
    assert all(rows[k] == key[k] for k in ["currency", "scale", "dates"])
    for field, v in key["fields"].items():
        assert all(rows["fields"][field][k] == a for k, a in v.items())
    assert bool(rows["ratios"]) == (code not in ("SMGR", "UNVR"))
    if code == "SMGR":
        assert rows["bridge"]["values"] == ["1700000", "2050000"]
        assert rows["headers"]["12"]["date_conflict"]
    if code == "UNVR":
        assert rows["headers"]["4"]["scope"] == "Unconfirmed"
    if code == "BIRD":
        assert rows["fields"]["CL"]["method"] == "wrapped label"
    if os.getenv("CHECK_VISION") == "1":
        live = analyze(code, content(code), None)
        assert live["result"] == rows

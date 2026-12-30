"""Frozen results, inference parity and borrower-boundary controls."""

import hashlib
import json
from pathlib import Path
import pytest
from credit_review.scope.catalog import DATA, SOURCES, path_for, roster, read
from credit_review.scope.anchors import inventory, select
from credit_review.scope.safety import needs_local_check, corroborates
from credit_review.scope.reader import review
from scripts.scope_metrics import score, summarize

OUT = Path("reports/scope")


def load(p):
    return json.loads(p.read_text())


@pytest.mark.parametrize("suffix,source", [("", "sources"), ("2", "fresh_sources")])
def test_locks(suffix, source):
    locked = load(DATA / f"lock{suffix}.json")
    for name, digest in locked["files"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest
    assert (
        hashlib.sha256((DATA / (source + ".json")).read_bytes()).hexdigest()
        == load(DATA / f"protocol{suffix}.json")["sources"]
    )
    assert not set(load(DATA / "sources.json")).intersection(load(DATA / "fresh_sources.json"))


@pytest.mark.parametrize("split", ["dev", "blind", "regression", "fresh"])
def test_scorecards(split):
    traces = load(OUT / f"{split}_traces.json")
    labels = load(DATA / f"{split}_labels.json")
    assert summarize(score(traces, labels)) == load(OUT / f"{split}_scores.json")


def task(name, bank="OCBC"):
    return dict(metric="DER", entity=name, bank=bank)


def test_parent_and_subsidiary_share_a_page():
    p = [
        "Company (Continued) PT Bank OCBC Minimum DER 2x. SUB (continued) PT Bank OCBC Maximum DER 1.5x."
    ]
    qs = [task("Company"), task("SUB")]
    rows = inventory(p, qs)
    assert [select(rows, q)[1]["value"] for q in qs] == ["2", "1.5"]
    assert not select(rows, task("SUB", "Mandiri"))[1]
    assert review(lambda *_: ("1", 5), rows, p, qs[1])["checked"]["value"] == "1.5"
    assert not review(lambda *_: ("9", 5), rows, p, qs[1])["checked"]


def test_directions_disagree_hold_without_call():
    q = task("SUB")
    pages = ["SUB harus menjaga OCBC DER maksimum 1,25x. Minimum DER 1.25x."]
    result = review(lambda *_: pytest.fail("No call needed"), inventory(pages, [q]), pages, q)
    assert result["status"] == "competing limits" and result["checked"] is None


def test_syndicate_lender_alone_is_insufficient():
    page = "PT Bank OCBC syndicated credit agreement maximum DER 1.2x"
    assert needs_local_check([page], task("SUB"), {"page": 1, "pos": 41})
    assert not needs_local_check(
        ["Syndicated loan. PT Bank OCBC new agreement minimum DER 1x"],
        task("SUB"),
        {"page": 1, "pos": 44},
    )


def test_ocr_does_not_replace_the_native_source():
    x = dict(page=13, op=">=", value="1.25")
    assert corroborates(x, dict(x, value="1.250"))
    assert not corroborates(None, x)
    assert not corroborates(x, dict(x, op=">"))
    assert not corroborates(x, dict(x, page=14))


@pytest.mark.parametrize("code", list(SOURCES))
def test_production_replays_original_pdf_and_captured_model_choice(code):
    if not path_for(code).exists():
        pytest.skip("Source snapshot optional")
    pages, rows = read(code)
    split = "fresh" if SOURCES[code]["split"] == "fresh" else "regression"
    traces = {t["id"]: t["scope"] for t in load(OUT / (split + "_traces.json"))}
    for q in roster(code):
        expected = traces[q["id"]]
        result = review(lambda *_: (expected["raw"], expected["ms"]), rows, pages, q)
        assert result["digest"] == expected["digest"]
        if q["id"] == "F05":
            assert result["status"] == "facility uncertain" and not result["checked"]
        else:
            assert result == expected

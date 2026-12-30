"""Contract, provenance, retrieval and abstention regressions. No external weights required."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path
import numpy as np
import pytest
from credit_review.hybrid.pages import windows, excerpt, read_all
from credit_review.hybrid.guard import parse, support
from credit_review.hybrid.pick import validate_pick
from credit_review.hybrid.ranking import Lexical, search
from credit_review.hybrid.ocr import snippet_errors
from scripts.hybrid_scorecard import build


def test_locked_replay():
    sheet = build()
    assert sheet == json.loads(Path("reports/hybrid/scorecard.json").read_text())
    assert sheet["test"]["retrieval"]["BM25"]["hit3"] == 16
    assert sheet["test"]["readers"]["Qwen"]["unsupported"] == 2


def test_window_provenance():
    pages = ["", " ".join(str(i) for i in range(180)), "empty"]
    rows = windows(pages)
    assert [x["offset"] for x in rows] == [0, 52, 104, 0]
    assert rows[1]["page"] == 2
    assert excerpt(pages, rows[1]).split() == [str(i) for i in range(28, 152)]


def test_revision_before_parse(tmp_path):
    path = tmp_path / "demo.pdf"
    path.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="revision"):
        read_all(path, dict(sha256="not this version"))


class Fake:
    def encode(self, items):
        return np.array([[1.0, 0.0]])

    def predict(self, q, items):
        return np.array([float("desired" in text) for text in items])


def test_five_orders_and_page_deduplication():
    rows = windows(["DSCR " * 110, "desired match", "equity"])
    vec = np.array([[0.0, 1.0], [0.0, 1.0], [0.5, 0.5], [1.0, 0.0]])
    orders, t = search(rows, Lexical(rows), vec, Fake(), Fake(), "DSCR")
    assert len(orders) == 5 and orders["BM25"][0]["page"] == 1
    assert orders["Dense"][0]["page"] == 3 and orders["Rerank"][0]["page"] == 2
    assert all(
        {x["page"] for x in hits} == {1, 2, 3} and len(hits) == 3 for hits in orders.values()
    )
    assert all(ms >= 0 for ms in t.values())
    with pytest.raises(ValueError):
        search(rows, Lexical(rows), vec, Fake(), Fake(), "...")


@pytest.mark.parametrize(
    "raw", ['["<=",3]', '["=","3"]', '["<","-1"]', '{"x":3}', '[">","1.2"] more', "null"]
)
def test_bad_schema_is_not_abstention(raw):
    assert parse(raw) is None
    assert parse("[]") == ()


def test_operator_unit_and_conflict():
    text = "Debt to Equity Ratio (DER) kurang dari 230%."
    assert support(text, "DER", '["<","2.3"]') == "phrase match"
    assert support(text, "DER", '["<=","2.3"]') == "unconfirmed"
    assert validate_pick(text, "DER", "1")[1]["value"] == "2.3"
    assert validate_pick(text, "DSCR", "1")[1] is None
    assert validate_pick(text, "DER", "0") == ("abstained", None)
    assert validate_pick(text, "DER", "9") == ("invalid", None)
    assert validate_pick(text + " Maximum DER 2x", "DER", "1")[1] is None
    assert parse('[">=","1.250"]') == (">=", Decimal("1.25"))


def test_ocr_local_span():
    assert snippet_errors("1,25", "ratio 1,25 kali") == 0
    assert snippet_errors("1,25", "ratio 1.25 kali") == 1


@pytest.mark.skipif(
    not Path(".local-pdfs/hybrid/ZATA.pdf").exists(), reason="public snapshots optional"
)
def test_production_replays_actual_candidate_decisions():
    import csv

    sources = json.loads(Path("data/hybrid/sources.json").read_text())
    qs = {q["id"]: q for q in json.loads(Path("data/hybrid/queries.json").read_text())}
    out = Path("reports/hybrid")
    runs = json.loads((out / "ranks.json").read_text())
    traces = json.loads((out / "choices.json").read_text())
    with (out / "choices.csv").open() as f:
        states = {(x["id"], x["model"]): x["status"] for x in csv.DictReader(f)}
    for code, meta in sources.items():
        p = read_all(Path(".local-pdfs/hybrid") / (code + ".pdf"), meta)
        w = windows(p)
        for row in traces:
            i = row["id"]
            if qs[i]["doc"] != code:
                continue
            ctx = excerpt(p, w[runs[i]["ranks"]["BM25"][0]["index"]])
            assert hashlib.sha256(ctx.encode()).hexdigest() == row["digest"]
            assert (
                validate_pick(ctx, qs[i]["metric"], row["response"])[0] == states[i, row["model"]]
            )

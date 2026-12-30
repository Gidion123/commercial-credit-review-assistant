"""Snapshot tests are conditional, grammar and missing-data checks run everywhere."""

import json
from decimal import Decimal

import pytest

from credit_review.filings import pages
from credit_review.filings.clauses import choose, scan
from credit_review.filings.context import caution, evidence_note
from credit_review.service import ROOT

AUDIT = json.loads((ROOT / "data/filings/audit.json").read_text())


@pytest.mark.parametrize("code", pages.CATALOG)
def test_file(code):
    if not (pages.DIRECTORY / f"{code}.pdf").exists():
        pytest.skip("Source PDFs kept out of version control")
    n, hits = pages.inspect_filing(code)
    assert len(hits) == sum(k == code and pg is not None for k, _, _, _, pg, _, _ in AUDIT)
    for k, bank, party, metric, pg, op, value in AUDIT:
        if k != code:
            continue
        term = choose(hits, bank, party, metric)
        if pg is None:
            assert term is None
            continue
        assert 0 < pg <= n and (term.page, term.op, Decimal(term.value)) == (pg, op, Decimal(value))
        png, rects = pages.preview(code, term)
        assert png.startswith(b"\x89PNG") and rects > 0
        note = evidence_note(code, term, "Source only")
        assert f"#page={pg}" in note and term.phrase in note and pages.CATALOG[k]["sha256"] in note
        if k == "S06" and party == "Wynncor Bali":
            assert term.waiver and "waiver" in caution(k, term)
        if k == "S01" and bank == "CTBC":
            assert "differ" in caution(k, term)


def test_unverified_snapshot(monkeypatch, tmp_path):
    monkeypatch.setattr(pages, "DIRECTORY", tmp_path)
    with pytest.raises(FileNotFoundError):
        pages.inspect_filing("S01")
    (tmp_path / "S01.pdf").write_bytes(b"%PDF-unknown")
    with pytest.raises(ValueError):
        pages.inspect_filing("S01")
    with pytest.raises(KeyError):
        pages.inspect_filing("../evil")


def test_parallel_duplicate():
    text = (
        "PT Bank OCBC NISP Tbk DSCR minimum 1,24 kali PT Bank CTBC Indonesia DSCR minimum 1,13 kali"
    )
    hits = scan([dict(page=2, source=text)], "parallel")
    assert choose(hits, "CTBC", "Company", "DSCR").value == "1.13"
    assert choose(hits + hits, "CTBC", "Company", "DSCR") is None
    assert choose(hits, "CTBC", "Company", "Adj DSCR") is None


def test_table_boundary():
    text = "Financial ratio covenant PT Bank OCBC NISP Tbk PT Alpha - Current Ratio minimum 1,4 kali PT Beta - Debt Service Coverage Ratio Account minimal 1,2 kali"
    hits = scan([dict(page=3, source=text)], "table")
    assert len(hits) == 1
    assert choose(hits, "OCBC", "Alpha", "CR").value == "1.4"
    assert not choose(hits, "OCBC", "Beta", "DSCR")


@pytest.mark.parametrize(
    "raw,status",
    [
        ('["P83","<=","2.50"]', "matched"),
        ('["P83",">=","2.50"]', "rejected"),
        ('["P82","<=","2.5"]', "rejected"),
        ('["P83","<=","25"]', "rejected"),
        ('["P83","<=","NaN"]', "rejected"),
        ('["P83","<=",2.5]', "rejected"),
        ("{}", "rejected"),
    ],
)
def test_reader(raw, status):
    from unittest.mock import Mock
    from credit_review.filings.verification import check_term

    worker = Mock()
    worker.extract.return_value = {"response": raw}
    term = scan([dict(page=83, source="PT Bank OCBC NISP DER maksimal 2,5 kali")], "parallel")[0]
    assert check_term(worker, term, "E7")["status"] == status
    assert worker.extract.call_args.args[1].endswith(term.phrase)
    assert "OCBC" not in worker.extract.call_args.args[1]
    worker.extract.side_effect = TimeoutError()
    assert check_term(worker, term, "E7")["status"] == "unavailable"

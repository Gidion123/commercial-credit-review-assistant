"""Test source linkage independently from model fluency and stored evaluation labels."""

from lab.provenance import matches_record
import json
from pathlib import Path
import pytest
from credit_review.layout.catalog import DATA, TASKS, candidates, path_for, verified, inspect_table
from credit_review.layout.reader import evaluate, trace, assess, resolve
from credit_review.layout.structured import merged, annual, choices_for
from credit_review.layout.identity import agreement

OUT = Path("reports/layout")


def load(p):
    return json.loads(p.read_text())


@pytest.mark.parametrize("name", ["protocol", "lock", "extra_lock"])
def test_reference_locks(name):
    for p, digest in load(DATA / (name + ".json"))["files"].items():
        assert matches_record(p, digest)


def test_original_label_history():
    before = load(DATA / "transfer_labels.json")
    after = load(DATA / "transfer_corrected.json")
    assert [k for k in before if before[k] != after[k]] == ["T12"]
    assert before["T12"]["page"] is None and after["T12"]["page"] == 98


def test_no_issuer_overlap():
    sets = [{r["doc"] for r in load(DATA / f"{s}.json")} for s in ["dev", "held", "transfer"]]
    assert len(set.union(*sets)) == sum(map(len, sets))
    assert len(TASKS) == 96


def cell(x, y, s, width=60):
    return [x, y, x + width, y + 9, s]


def test_merged_bank_stays_but_subject_changes():
    rows = [
        cell(100, 130, "Lenders"),
        cell(265, 130, "Entity"),
        cell(550, 130, "Financial ratio covenant"),
        cell(60, 155, "PT Bank Example"),
        cell(207, 155, "AAA"),
        cell(430, 155, "Current ratio minimum 1.0x"),
        cell(207, 179, "BBB"),
        cell(430, 179, "Current ratio minimum 1.2x"),
        cell(60, 202, "PT Bank Other"),
        cell(430, 202, "Current ratio minimum 8x"),
    ]
    index = ([], {3: merged(rows, 3)})
    for name, v in [("AAA", "1.0"), ("BBB", "1.2")]:
        found = choices_for(index, dict(entity=name, bank="Example"))
        assert [r["value"] for r in found] == [v]
    assert not choices_for(index, dict(entity="BBB", bank="Other"))


def test_reversed_comparative_columns():
    rows = [
        cell(380, 145, "2023"),
        cell(535, 145, "2024"),
        cell(130, 165, "Entitas Anak"),
        cell(130, 180, "Rasio lancar"),
        cell(380, 181, "≥ 7 kali"),
        cell(535, 180, "≥ 2 kali"),
    ]
    hits = annual(rows, 6, [cell(140, 687, "PT Bank Example")])
    assert len(hits) == 1 and hits[0]["value"] == "2"
    assert hits[0]["year"]["text"] == "2024" and hits[0]["bank"]["page"] == 5
    assert not annual(rows, 6, [])


def test_lane_isolation_and_lender_reset():
    q = dict(bank="BNI", entity="AAA", metric="CR")

    def row(y, text):
        return dict(text=text, bounds=[100, y, 450, y + 9])

    prior = [row(780, "AAA memperoleh fasilitas dari BNI")]
    term = row(150, "Current ratio minimum 1x")
    for side, extra, eligible in [
        ("left", [], True),
        ("right", [], False),
        ("left", [row(128, "PT Bank Mandiri")], False),
    ]:
        found = trace({1: {"left": prior}, 2: {side: extra + [term]}}, [q])
        assert bool(resolve(*found[0], q)) == eligible


def test_identity_requires_parties_and_rejects_section_change():
    def mark(text, y):
        return None, [], dict(text=text, page=3, bounds=[20, y, 380, y + 10])

    h = [
        mark("Perjanjian Kredit No. 81/XYZ/2025", 412),
        mark("AAA memperoleh fasilitas", 423),
        mark("Kredit dari BNI", 436),
    ]
    term = dict(entity="AAA", lender="BNI", bank=h[-1][-1], index=3)
    assert agreement(term, h)["reference"] == "81/XYZ/2025"
    assert not agreement(dict(term, entity="BBB"), h)
    assert not agreement(term, h + [mark("PT Bank Other", 455)])


def test_equal_amount_cannot_merge_distinct_contracts():
    opts = [
        dict(page=20, value="1.0", op=">=", metric="CR", agreement={"reference": ref})
        for ref in ["A", "B"]
    ]
    assert assess(opts, {"metric": "CR"}) == ("multiple facilities", None)


@pytest.mark.parametrize("answer", ["", "0", "01", "²", "2", "1.0", "[1]"])
def test_reader_must_choose_exact_slot(answer):
    opts = [dict(page=4, op=">=", metric=m, value="1") for m in ["CR", "DSCR"]]
    assert evaluate(opts, dict(metric="CR"), lambda *_: (answer, 12))["proposal"] is None


@pytest.mark.parametrize("code", sorted({q["doc"] for q in TASKS.values()}))
def test_serving_parity_on_local_pdfs(code):
    if not path_for(code).exists():
        pytest.skip("Optional verified PDF")
    archived = {
        r["id"]: r
        for split in ["revised", "collateral"]
        for r in load(OUT / f"{split}_traces.json")
    }
    for k, opts in candidates(code).items():
        trace = archived[k]
        result = evaluate(opts, TASKS[k], lambda *_: (trace["raw"], trace["ms"]))
        assert result["status"] == trace["status"]
        r = result["proposal"]
        if r:
            assert all(
                r[field] == trace["layout"][field] for field in ["page", "value", "op", "bounds"]
            )
            assert r["bank"]["page"] == trace["layout"]["bank_page"]
            if k in load(OUT / "agreements.json"):
                assert r["agreement"]["reference"] == load(OUT / "agreements.json")[k]["reference"]
            if k == "T07":
                assert r["related"]["page"] == 97


@pytest.mark.parametrize("code", ["JSMR", "LPKR"])
def test_live_table_regression(code):
    if not path_for(code).exists():
        pytest.skip("Optional verified PDF")
    content = verified(code)
    for n, expected in load(DATA / "table_labels.json")[code].items():
        rows, bands = inspect_table(content, int(n))
        if rows:
            for name, date in expected.items():
                (r,) = [x for x in rows if name in x["name"]]
                assert r["maturity"] == date
                if date:
                    assert "100%" in r["terms"]["DSCR"]["text"]
                    assert ("500%" if "Jogja" in name else "70:30") in r["terms"]["DER"]["text"]
                else:
                    assert r["terms"] == {}
        else:
            assert len(bands) == 1
            for key, value in zip(["limit", "rate", "maturity"], expected):
                assert (
                    bands[0].get(key, {}).get("text", "").split("/")[0].strip() or None
                ) == value

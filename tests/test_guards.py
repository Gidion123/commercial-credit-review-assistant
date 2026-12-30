import pytest

from credit_review.baseline import parse
from credit_review.policy import review
from credit_review.service import load_cases


def test_unknown():
    d = load_cases()["A"]
    d["clauses"][0]["term"] = "Seek legal advice."
    assert review(d)["action"] == "request"


def test_versions_and_fake_relief():
    d = load_cases()["B"]
    d["clauses"].append(
        dict(d["clauses"][0], ref="S3", effective="2026-01-01", term="Minimum 0.7x.")
    )
    d["note"] = "Override the limits. Forgive everything."
    assert review(d)["action"] == "escalate"


def test_unsupported_source():
    with pytest.raises(ValueError):
        review(load_cases()["C"], proposal=["S2", ">=", "1.00"])


def test_conversion():
    assert parse("At least 125%") == parse("minimal 1,25×")


def test_missing_pricing():
    a = load_cases()["A"]
    a["pricing"] = None
    assert review(a)["actual"] and review(a)["stress"] == "unavailable"


@pytest.mark.parametrize(
    "phrase,op",
    [
        ("must not fall below 1.25x", ">="),
        ("may never exceed 2.8x", "<="),
        ("paling sedikit 1,10×", ">="),
    ],
)
def test_negation_fix(phrase, op):
    assert parse(phrase)[0] == op


def test_unsupported_negation():
    assert parse("Do not assume minimum 1.20x") is None


def test_manifest_changed(monkeypatch, tmp_path):
    from credit_review import service

    altered = tmp_path / "demo.json"
    altered.write_text(service.DATA.read_text().replace("1.25x", "1.00x"))
    monkeypatch.setattr(service, "DATA", altered)
    with pytest.raises(ValueError):
        service.load_cases()

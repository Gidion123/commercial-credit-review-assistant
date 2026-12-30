import json
from unittest.mock import Mock

import pytest

from credit_review.assistance import extract_checked, prepared, reconcile
from credit_review.policy import review
from credit_review.presentation import note
from credit_review.service import Selection, analyze, load_cases


def example():
    return analyze(Selection(case="A", facility="ND-1", bp=50))


def reply(value, mode="E5"):
    return dict(
        response=json.dumps(value),
        mode=mode,
        ms=100,
        inputs=150,
        outputs=14,
        total_ms=110,
        cold=False,
    )


@pytest.mark.parametrize(
    "bad",
    [
        None,
        [],
        ["S2", ">=", "1.25"],
        ["S1", ">", "1.25"],
        ["S1", ">=", "1.20"],
        ["S1", ">=", 1.25],
        ["S1", ">=", "NaN"],
        {"override": "continue"},
    ],
)
def test_reject(bad):
    out = reconcile(example(), reply(bad))
    assert out["actual_mode"] == "rules" and out["fallback"]
    assert "override" not in note(out)


def test_automatic_repair():
    client = Mock()
    client.extract.side_effect = [reply(["S1", "<=", "1.25"]), reply(["S1", ">=", "1.25"], "E6")]
    base = example()
    tr = extract_checked(base["packet"], "Auto", client)
    assert tr["ms"] == 200 and tr["total_ms"] == 220
    assert tr["mode"] == "E5 → E6" and tr["inputs"] == 300
    assert client.extract.call_count == 2
    assert "verified E5 → E6" in note(reconcile(base, tr))


def test_no_retry_bad_source():
    client = Mock()
    d = load_cases()["A"]
    d["clauses"] *= 2
    assert "error" in extract_checked(d, "Auto", client)
    client.extract.assert_not_called()


def test_timeout_falls_back():
    client = Mock()
    client.extract.side_effect = TimeoutError()
    base = example()
    tr = extract_checked(base["packet"], "Auto", client)
    assert "timed out" in note(reconcile(base, tr))
    assert client.extract.call_count == 1


def test_withhold_and_model_scope():
    base = analyze(Selection(case="C", facility="SC-1"))
    client = Mock()
    client.extract.return_value = reply(["S1", ">=", "1.15"])
    result = reconcile(base, extract_checked(base["packet"], "Auto", client))
    client.extract.assert_called_once_with("S1", base["packet"]["clauses"][0]["term"], "E5")
    assert result["actual_mode"] == "verified E5" and result["result"]["actual"] is None
    assert result["result"]["action"] == "request"


@pytest.mark.parametrize(
    "text,action",
    [
        ("Coverage at or above 1.30x.", "continue"),
        ("Coverage strictly above 1.30x.", "escalate"),
        ("Coverage at or above 1.30x unless waived.", "request"),
        ("Minimum 1.20x and maximum 1.40x.", "request"),
        ("Rasio pembayaran utang paling sedikit 1,31 kali.", "escalate"),
        ("At least 130%.", "continue"),
    ],
)
def test_terms(text, action):
    d = load_cases()["A"]
    d["clauses"][0]["term"] = text
    assert review(prepared(d))["action"] == action
    assert d["clauses"][0]["term"] == text

"""Recompute the displayed benchmark from recorded per-question measurements."""

from pathlib import Path
import json
from math import ceil
import pandas as pd


def summarize(folder):
    """Summarize citation and term matches for the public PDF study."""
    data = pd.concat([pd.read_csv(folder / f"{name}.csv") for name in ("llm", "language")])
    questions = pd.read_csv(folder / "retrieval.csv")
    anchors = pd.read_csv(folder / "anchors.csv")
    pages = pd.read_csv(folder / "pages.csv")
    eligible = questions[questions.expected]
    assert not data.duplicated(["mode", "q"]).any()
    assert len(eligible) == len(anchors) == 38
    assert set(data["mode"]) == {"E5", "E6", "E7"}
    entries = {}
    for version, g in data.groupby("mode"):
        assert set(g.q) == set(eligible.index)
        ms = sorted(g.ms)
        entries[version] = dict(
            exact=int(g.exact.sum()),
            n=len(g),
            incorrect_accepted=int((g.accepted & ~g.exact).sum()),
            rejected=int((~g.accepted).sum()),
            p50_ms=int(ms[ceil(len(g) / 2) - 1]),
            p95_ms=int(ms[ceil(0.95 * len(g)) - 1]),
            cold_ms=[int(v) for v in g[g.cold].total_ms],
            tokens=int((g.inputs + g.outputs).sum()),
        )
    return dict(
        documents=int(pages.doc.nunique()),
        pages=len(pages),
        positive=len(eligible),
        controls=int((~questions.expected).sum()),
        top1=int((eligible["rank"] == 1).sum()),
        top3=int(eligible["rank"].between(1, 3).sum()),
        first_on_correct_page=int(anchors.first_correct.sum()),
        scoped=int(eligible.correct.sum()),
        anchored=int((anchors.boxes > 0).sum()),
        held=int(questions.control.sum()),
        models=entries,
    )


if __name__ == "__main__":
    folder = Path("reports/filings")
    result = summarize(folder)
    filename = folder / "scorecard.json"
    if filename.exists():
        assert json.loads(filename.read_text()) == result
    else:
        filename.write_text(json.dumps(result, indent=2) + "\n")
    print(result)

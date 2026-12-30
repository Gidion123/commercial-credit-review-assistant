"""Contrast fixed front pages, exact-title search and semantic reranking."""

import re


def shortlist(pages):
    """Limit ranking to numeric pages with enough statement cues."""
    return [p for p in pages if p["numbers"] >= 4 and (p["title"] or p["hits"] >= 2)][:32]


def query(p):
    """Construct the text used to distinguish statement pages from notes."""
    s = p["header"]
    pos = re.search(
        r"laporan posisi keuangan|consolidated statements? of financial position|balance sheets?|\bneraca\b",
        s,
    )
    if pos:
        s = s[max(0, pos.start() - 45) :]
    return re.sub("[0-9.,/]+", " ", s)[:440]


def choose(pages, margins):
    """Combine page features with optional classifier margins."""
    candidates = shortlist(pages)
    ranking = []
    for p, m in zip(candidates, margins, strict=True):
        text = p["header"]
        penalty = bool(
            re.search(
                "daftar isi|supplementary information|informasi tambahan|parent entity only|entitas induk saja|catatan atas laporan keuangan konsolidasian untuk",
                text,
            )
        )
        score = (
            4 * p["title"]
            + p["scope"]
            + min(2, p["numbers"] // 6)
            + min(2, p["hits"])
            + 4 * m
            - 6 * penalty
        )
        ranking.append(
            dict(page=p["page"], lex=p["lex"], score=round(score, 3), margin=m, source=p["source"])
        )

    def cluster(order):
        """Find consecutive high-scoring pages that belong to the same statement."""
        eligible = [p for p in order if p["score"] >= 6.0]
        runs = []
        for r in eligible:
            if not runs or r["page"] != runs[-1][-1]["page"] + 1:
                runs.append([])
            runs[-1].append(r)
        best = max(runs, key=lambda a: sum(x["score"] for x in a[:4]), default=[])
        return [x["page"] for x in best[:4]]

    return dict(
        front=[1, 2, 3],
        lexical=[p["page"] for p in ranking if p["lex"] >= 8][:4],
        hybrid=cluster(ranking),
        ranking=ranking,
    )

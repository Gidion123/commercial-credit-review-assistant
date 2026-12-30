"""Compare lexical, vector and fused rankings at the page level."""

from collections import Counter
import math
import re
import time
import numpy as np


def tokens(text):
    """Tokenize case-insensitively while preserving non-English letters."""
    return re.findall(r"[^\W_]+", text.casefold())


class Lexical:
    """Rank passages using term frequency and document length."""

    def __init__(self, rows):
        """Precompute term counts and document lengths for this collection."""
        self.freq = [Counter(tokens(row["text"])) for row in rows]
        self.length = np.array([sum(c.values()) for c in self.freq], dtype=float)
        df = Counter(t for row in self.freq for t in row)
        self.idf = {
            t: math.log(1 + (len(rows) - count + 0.5) / (count + 0.5)) for t, count in df.items()
        }
        self.norm = 1.5 * (0.25 + 0.75 * self.length / max(1, self.length.mean()))

    def score(self, query):
        """Compute a lexical score for each indexed passage."""
        output = np.zeros(len(self.freq))
        for t in sorted(set(tokens(query))):
            if t not in self.idf:
                continue
            f = np.array([c[t] for c in self.freq])
            output += self.idf[t] * f * 2.5 / (f + self.norm)
        return output


def fuse(*orders):
    """Combine rank positions without assuming the scoring scales match."""
    scores = Counter()
    for order in orders:
        for i, key in enumerate(order, 1):
            scores[key] += 1 / (20 + i)
    return sorted(scores, key=lambda key: (-scores[key], key))


def page_order(rows, score):
    """Keep the highest-scoring passage for each physical page."""
    best = {}
    for j in np.argsort(-score, kind="stable"):
        best.setdefault(rows[j]["page"], int(j))
    return list(best), best


def search(rows, lex, vectors, encoder, reranker, query):
    """Compare lexical, dense, fused and reranked results for the same query."""
    if not tokens(query):
        raise ValueError("Empty query")
    start = time.perf_counter()
    lexical = lex.score(query)
    bm, bi = page_order(rows, lexical)
    middle = time.perf_counter()
    dense = vectors @ encoder.encode([query])[0]
    sem, si = page_order(rows, dense)
    fused = fuse(bm, sem)
    flat = fuse(
        np.argsort(-lexical, kind="stable").tolist(), np.argsort(-dense, kind="stable").tolist()
    )
    passage = {}
    for j in flat:
        passage.setdefault(rows[j]["page"], j)
    shortlist = fused[:8]
    ids = list(dict.fromkeys(j for p in shortlist for j in (bi[p], si[p], passage[p])))
    before = time.perf_counter()
    logits = reranker.predict(query, [rows[j]["text"] for j in ids])
    cross = {}
    for i in np.argsort(-logits, kind="stable"):
        j = ids[i]
        cross.setdefault(rows[j]["page"], j)
    rr = list(cross) + fused[8:]
    blended = fuse(bm, sem, rr)
    times = dict(
        bm25=(middle - start) * 1000,
        dense=(before - middle) * 1000,
        rerank=(time.perf_counter() - before) * 1000,
    )
    orders = {"BM25": bm, "Dense": sem, "Hybrid": fused, "Rerank": rr, "Blend": blended}
    selected = {
        "BM25": bi,
        "Dense": si,
        "Hybrid": passage,
        "Rerank": {**passage, **cross},
        "Blend": {**passage, **cross},
    }
    return {
        method: [dict(page=n, index=selected[method][n]) for n in order[:10]]
        for method, order in orders.items()
    }, times

"""Local retrieval only. Return row identifiers rather than generated loan terms."""

import json
import sys
from credit_review.hybrid.encoder import Encoder, ReRank
from credit_review.hybrid.ranking import Lexical, search

if __name__ == "__main__":
    encoder, reranker = Encoder(), ReRank()
    for line in sys.stdin:
        rows, query, _ = json.loads(line)
        ranks, timing = search(
            rows, Lexical(rows), encoder.encode([r["text"] for r in rows]), encoder, reranker, query
        )
        print(
            json.dumps(dict(indices=[h["index"] for h in ranks["Blend"][:5]], timings=timing)),
            flush=True,
        )

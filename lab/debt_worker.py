"""Score a small local shortlist of debt disclosures with bilingual MiniLM."""

import json
import sys
from time import perf_counter
from credit_review.hybrid.encoder import Encoder


def rerank(model, texts, queries):
    """Score candidate debt disclosures against the relevant search questions."""
    t = perf_counter()
    z = model.encode(queries + texts)
    sim = z[len(queries) :] @ z[: len(queries)].T
    return dict(
        scores=[round(float(max(row)), 5) for row in sim], ms=round(1000 * (perf_counter() - t))
    )


if __name__ == "__main__":
    model = Encoder()
    for line in sys.stdin:
        texts, queries, _ = json.loads(line)
        print(json.dumps(rerank(model, texts, queries)), flush=True)

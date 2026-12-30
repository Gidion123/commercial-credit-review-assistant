"""Offline search and text inference. Requests use public document and task IDs."""

import gc
from functools import lru_cache
import json
from pathlib import Path
import sys

import torch
from credit_review.hybrid.encoder import Encoder, ReRank, matrix, BASE
from credit_review.hybrid.pages import read_all, windows, excerpt
from credit_review.hybrid.ranking import Lexical, search
from credit_review.hybrid.readers import get_pair, predict, choose
from credit_review.hybrid.guard import support
from credit_review.hybrid.pick import validate_pick

sources = json.loads(Path("data/hybrid/sources.json").read_text())
tasks = {x["id"]: x for x in json.loads(Path("data/hybrid/queries.json").read_text())}


@lru_cache(maxsize=1)
def engines():
    """Initialize the retrieval models inside the worker."""
    return Encoder(), ReRank()


@lru_cache(maxsize=3)
def index(code, stamp):
    """Reuse an issuer index only for the requested revision."""
    pages = read_all(BASE / (code + ".pdf"), sources[code])
    rows = windows(pages)
    return pages, rows, Lexical(rows), matrix(code, rows, engines()[0])


class Session:
    """Maintain search and reader resources across requests."""

    def __init__(self):
        """Initialize the per-worker retrieval state."""
        self.pair = None
        self.model = None
        self.active = None

    def run(self, request, action):
        """Dispatch a search or reading request to the appropriate model."""
        q = tasks[request["id"]]
        code = q["doc"]
        path = BASE / (code + ".pdf")
        stamp = path.stat().st_mtime_ns
        if action == "search":
            torch.set_num_threads(5)
            query = request["query"]
            if not 1 <= len(query) <= 220:
                raise ValueError("Invalid query")
            pages, rows, lex, vectors = index(code, stamp)
            ranks, timings = search(rows, lex, vectors, *engines(), query)
            self.active = (q["id"], stamp, ranks)
            return dict(ranks=ranks, timings=timings)
        if (
            action not in ("read", "pick")
            or q["metric"] == "WAIVER"
            or not self.active
            or self.active[:2] != (q["id"], stamp)
        ):
            raise ValueError("Repeat search first")
        hit = request["hit"]
        if not any(hit in rr for rr in self.active[2].values()):
            raise ValueError("Unknown passage")
        pages, rows, _, _ = index(code, stamp)
        context = excerpt(pages, rows[hit["index"]])
        name = request["name"]
        torch.set_num_threads(6)
        if name != self.model:
            self.pair = None
            self.model = None
            gc.collect()
            self.pair = get_pair(name)
            self.model = name
        if action == "read":
            result = predict(self.pair, q, context)
            return dict(**result, status=support(context, q["metric"], result["response"]))
        result = choose(self.pair, q, context)
        status, item = validate_pick(context, q["metric"], result["response"])
        return dict(**result, status=status, item=item)


if __name__ == "__main__":
    session = Session()
    for line in sys.stdin:
        try:
            request, _, action = json.loads(line)
            output = session.run(request, action)
        except Exception as error:
            output = dict(error=type(error).__name__)
        print(json.dumps(output), flush=True)

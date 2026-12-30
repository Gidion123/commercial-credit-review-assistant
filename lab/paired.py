"""Post-hoc E6 run. Reuse inputs, never read labels in the generator."""

from pathlib import Path
import time
import json
from credit_review.baseline import applicable
from lab.live_worker import infer, load


def run(folder):
    """Evaluate the same packets across the paired experiment conditions."""
    data = json.loads((folder / "packets.json").read_text())
    start = time.perf_counter()
    pair = load()
    load_ms = round(1000 * (time.perf_counter() - start))
    with (folder / "second.jsonl").open("x") as f:
        for d in data:
            (one,) = applicable(d)
            r = infer(pair, one["ref"], one["term"], "E6")
            print(json.dumps(dict(id=d["id"], load_ms=load_ms, **r)), file=f, flush=True)


if __name__ == "__main__":
    run(Path("../Private evaluation - Commercial Credit Review/live12"))

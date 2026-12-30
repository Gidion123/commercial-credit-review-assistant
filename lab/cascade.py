"""Measure the live retry path from scratch on the same development challenge."""

import json
import sys
from pathlib import Path

from credit_review.assistance import extract_checked
from credit_review.inference import LocalModel

if __name__ == "__main__":
    folder = Path("../Private evaluation - Commercial Credit Review/live12")
    if "--fresh" in sys.argv:
        folder = folder / "fresh"
    worker = LocalModel()
    try:
        with (folder / "cascade.jsonl").open("x") as f:
            for d in json.loads((folder / "packets.json").read_text()):
                row = extract_checked(d, "Auto", worker)
                if "error" in row:
                    raise RuntimeError(row["error"])
                row["path"] = row["mode"]
                row.update(id=d["id"], mode="Auto")
                print(json.dumps(row), file=f, flush=True)
    finally:
        worker.close()

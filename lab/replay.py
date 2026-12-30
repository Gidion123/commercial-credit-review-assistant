"""Optional development replay on demonstration packets only. No answer key required."""

import json
from pathlib import Path

from credit_review.policy import review
from lab.model import load, run


def main():
    """Exercise the original prompts on public demo fixtures without private labels."""
    pair = load()
    for d in json.loads(Path("data/demo.json").read_text()):
        for mode in ("E1", "E2"):
            out = run(pair, d, mode)
            try:
                p = json.loads(out["response"])
                if not isinstance(p, list):
                    raise ValueError("Invalid schema")
                result = review(d, 50, p)["action"]
            except (ValueError, TypeError):
                result = "rejected"
            print(d["id"], mode, out["response"], result, out["ms"], "ms")


if __name__ == "__main__":
    main()

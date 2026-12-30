"""Post-freeze, development-only prompt intervention. No labels or held-out packets."""

import json
import time
from pathlib import Path

import torch

from lab.model import load, prompt

FEW_SHOT = """
Worked micro-examples (different documents):
Ref Z7 says "Maximum of 1.75x." -> ["Z7","<=","1.75"]
Ref Z4 says "Strictly above 1.08x." -> ["Z4",">","1.08"]
Ref Z9 says "No more than 3.6x." -> ["Z9","<=","3.6"]
Borrower Acorn: ref Z1 belongs to Parent, ref Z2 belongs to Acorn and says "Minimum 1.02x." -> ["Z2",">=","1.02"]
For Oct 2024, old X1 is replaced by signed X8 effective July 2024 stating "at least 1.65x" -> ["X8",">=","1.65"]
For this new item output only the JSON using its own source IDs and figures.
"""


@torch.inference_mode()
def trial(path):
    """Record the few-shot prompt outputs in a new development file."""
    packets = json.loads(Path("data/development/packets.json").read_text())
    t = time.perf_counter()
    tok, model = load()
    load_ms = round(1000 * (time.perf_counter() - t))
    with path.open("x") as f:
        for d in packets:
            t = time.perf_counter()
            messages = prompt(d, "E2")
            messages[0]["content"] += FEW_SHOT
            text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            x = tok(text, return_tensors="pt").to(model.device)
            y = model.generate(**x, max_new_tokens=36, do_sample=False)[0, x.input_ids.shape[1] :]
            result = dict(
                id=d["id"],
                mode="E3",
                response=tok.decode(y, skip_special_tokens=True),
                ms=round(1000 * (time.perf_counter() - t)),
                inputs=x.input_ids.shape[1],
                outputs=len(y),
                device=str(model.device),
                load_ms=load_ms,
            )
            print(json.dumps(result), file=f, flush=True)


if __name__ == "__main__":
    import sys

    trial(Path(sys.argv[1]))

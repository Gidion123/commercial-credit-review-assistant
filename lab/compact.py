"""Exploratory ablation. Deterministic clause routing, model interprets one term only."""

import json
import sys
import time
from pathlib import Path

import torch

from credit_review.baseline import applicable
from lab.model import load

PROMPT = """Convert exactly one loan term to JSON ["reference","operator","decimal"]. Copy the supplied reference. Dictionary: minimum or at least means ">=", maximum or no more than means "<=", strictly above means ">", strictly below means "<". Preserve the decimal as a string without units. Return JSON only."""


@torch.inference_mode()
def trial(target, version="E4"):
    """Compare a scoped interpretation prompt on development packets only."""
    instruction = PROMPT
    if version == "E5":
        instruction += ' Output a FLAT ARRAY of THREE STRINGS. No keys or braces. Example for Ref Z7 minimum 1.03x: ["Z7",">=","1.03"]'
    packets = json.loads(Path("data/development/packets.json").read_text())
    t = time.perf_counter()
    tok, model = load()
    startup = round((time.perf_counter() - t) * 1000)
    with target.open("x") as f:
        for d in packets:
            t = time.perf_counter()
            candidates = applicable(d)
            assert len(candidates) == 1
            s = candidates[0]
            messages = [
                dict(role="system", content=instruction),
                dict(role="user", content=f"Reference: {s['ref']}\nTerm: {s['term']}"),
            ]
            prompt = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            x = tok(prompt, return_tensors="pt")
            y = model.generate(**x, max_new_tokens=36, do_sample=False)[0, x.input_ids.shape[1] :]
            row = dict(
                id=d["id"],
                mode=version,
                response=tok.decode(y, skip_special_tokens=True),
                ms=round((time.perf_counter() - t) * 1000),
                inputs=x.input_ids.shape[1],
                outputs=len(y),
                device="cpu",
                load_ms=startup,
            )
            print(json.dumps(row), file=f, flush=True)


if __name__ == "__main__":
    trial(Path(sys.argv[1]), *sys.argv[2:])

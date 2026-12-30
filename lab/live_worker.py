"""Text-only local subprocess entry point, shared by experiments and Streamlit."""

import sys
import json
import time
import re
from decimal import Decimal
import torch
from lab.compact import PROMPT
from lab.model import load

E5 = (
    PROMPT
    + ' Output a FLAT ARRAY of THREE STRINGS. No keys or braces. Example for Ref Z7 minimum 1.03x: ["Z7",">=","1.03"]'
)

E6 = (
    PROMPT
    + ' A cap is a maximum (<=). A floor is a minimum (>=). At or above includes equality. Output a FLAT ARRAY of THREE STRINGS. No keys or braces. Example for Ref Z7 maximum 2.03x: ["Z7","<=","2.03"]'
)


def units(term):
    """Normalize percentages and ratio notation for clause interpretation."""

    def convert(m):
        """Express the matched number as a ratio in decimal notation."""
        value = Decimal(m[1].replace(",", "."))
        return format(value / 100 if m[2] == "%" else value, "f") + "x"

    return re.sub(
        r"(?<![.,\d])([0-9]{1,4}(?:[.,][0-9]{1,5})?)\s*(%|×|kali|times|x)(?!\w)",
        convert,
        term,
        flags=re.I,
    )


@torch.inference_mode()
def infer(pair, ref, term, version):
    """Generate a bounded response for one routed clause."""
    started = time.perf_counter()
    tok, model = pair
    instruction = {"E5": E5, "E6": E6}[version]
    if version == "E6":
        term = units(term)
    messages = [
        dict(role="system", content=instruction),
        dict(role="user", content=f"Reference: {ref}\nTerm: {term}"),
    ]
    text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    x = tok(text, return_tensors="pt")
    y = model.generate(**x, max_new_tokens=36, do_sample=False)[0, x.input_ids.shape[1] :]
    return dict(
        mode=version,
        response=tok.decode(y, skip_special_tokens=True),
        ms=round((time.perf_counter() - started) * 1000),
        inputs=x.input_ids.shape[1],
        outputs=len(y),
        device=str(model.device),
    )


if __name__ == "__main__":
    t = time.perf_counter()
    pair = load()
    load_ms = round(1000 * (time.perf_counter() - t))
    for line in sys.stdin:
        try:
            result = dict(infer(pair, *json.loads(line)), load_ms=load_ms)
        except Exception:
            result = {"error": "model unavailable"}
        print(json.dumps(result), flush=True)

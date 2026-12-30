"""Offline evidence planning. Only the application can insert cited figures."""

import sys
import json
import time
import torch
from lab.model import load

PROMPTS = {
    "A": "Prioritize credit concerns for an analyst. Order all evidence IDs once each. Return only comma-separated IDs.",
    "B": "Rank the supplied evidence IDs for a credit review. Prioritize declining operating cash flow, then declining net profit, then other items. Use each supplied ID exactly once. Output exactly a comma-separated permutation such as C,P,R,B without other text. Do not add missing IDs.",
}


@torch.inference_mode()
def plan(pair, cards, mode):
    """Ask the local model to prioritize the supplied finding IDs."""
    start = time.perf_counter()
    tok, model = pair
    msgs = [
        dict(role="system", content=PROMPTS[mode]),
        dict(role="user", content=json.dumps(cards)),
    ]
    x = tok.apply_chat_template(
        msgs, tokenize=True, add_generation_prompt=True, return_tensors="pt"
    )
    out = model.generate(
        input_ids=x,
        attention_mask=torch.ones_like(x),
        max_new_tokens=16,
        do_sample=False,
        pad_token_id=tok.eos_token_id,
    )
    return dict(
        raw=tok.decode(out[0, x.shape[-1] :], skip_special_tokens=True).strip(),
        ms=round(1000 * (time.perf_counter() - start)),
    )


if __name__ == "__main__":
    torch.set_num_threads(5)
    pair = load()
    for line in sys.stdin:
        cards, mode, _ = json.loads(line)
        print(json.dumps(plan(pair, cards, mode)), flush=True)

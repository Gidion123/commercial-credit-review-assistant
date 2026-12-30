"""Keep the model downstream of the signed evidence and decimal arithmetic."""

from hashlib import sha256
import json
from time import perf_counter
from ..service import ROOT
from ..auto.review import proof
from ..inference import LocalModel
from .reader import tables, extract
from .locate import discover
from .metrics import assessment
from .brief import facts, render_memo

SOURCES = json.loads((ROOT / "data/finance/sources.json").read_text())


class MemoWorker(LocalModel):
    """Run optional prioritization outside the financial calculation process."""

    worker_module = "lab.credit_worker"


def content(code):
    """Read and verify the issuer document against its manifest."""
    source = SOURCES[code]
    raw = (ROOT / ".local-pdfs/finance" / (code + ".pdf")).read_bytes()
    if sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("Unexpected PDF revision")
    return raw


def review(code):
    """Combine statement discovery, extraction and accounting checks."""
    start = perf_counter()
    raw = content(code)
    meta = SOURCES[code]
    search = discover(raw, meta["sha256"])
    result = extract(search, tables(raw, search))
    return dict(
        code=code,
        source=meta,
        search=search,
        result=result,
        checks=assessment(result),
        review_only=True,
        ms=round(1000 * (perf_counter() - start)),
    )


def preview(data, key):
    """Render the source page for a selected financial field."""
    result = data["result"]
    adapted = dict(
        fields=result["fields"],
        headers={n: dict(year_boxes=h["anchors"]) for n, h in result["headers"].items()},
    )
    n = result["fields"][key]["page"]
    return proof(
        content(data["code"]),
        dict(result=adapted, source=data["source"], ranking=[dict(page=n, source="native")]),
        key,
    )


def memo(data, worker):
    """Ask the worker to order approved findings before rendering the memo."""
    result = data["result"]
    audit = data["checks"]
    cards = facts(result, audit)
    answer = worker.extract(cards, "B", "credit", timeout=120) if cards else dict(raw="")
    note = render_memo(data["code"], result, audit, answer["raw"])
    note.update(
        model="Qwen3-VL-2B-Instruct",
        prompt="B",
        inference_ms=answer.get("ms"),
        elapsed_ms=answer.get("total_ms"),
        cold=answer.get("cold"),
    )
    note["text"] += "\n\nSource PDF · " + data["source"]["url"]
    return note

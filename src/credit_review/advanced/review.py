"""Local inference and evidence. Serving never reads answer keys or cached experimental observations."""

from hashlib import sha256
import os
import json
from decimal import Decimal
from time import perf_counter
import subprocess
import pypdfium2 as pdf
from ..service import ROOT
from ..filings.pages import _LOCK
from ..inference import interpreter
from ..layout.lines import lines
from ..layout.reader import evaluate
from .facility import enhanced, indexes
from .ocr import ocr
from .guarded import choose, reconcile, FIELDS
from .bands import confirmed, scan

DATA = ROOT / "data/advanced"


def read(name):
    """Load the registered study resource by name."""
    return json.loads((DATA / (name + ".json")).read_text())


SOURCES = {k: v for f in ["sources", "extra"] for k, v in read(f).items()}
SCOPES = {k: v for f in ["dev", "blind", "transfer"] for k, v in read(f).items()}
TASKS = {q["id"]: q for f in ["dev_questions", "blind_questions"] for q in read(f)}
METRICS = tuple(k for k in FIELDS if k != "GP")


def path_for(code):
    """Resolve the local path for a registered issuer."""
    return ROOT / ".local-pdfs/advanced" / (code + ".pdf")


def verified(code):
    """Check the document revision before reading a page."""
    source = SOURCES[code]
    raw = path_for(code).read_bytes()
    if sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("Unverified PDF")
    return raw


def verify_assets():
    """Check the local document model assets before inference."""
    pins = json.loads((ROOT / "data/hybrid/assets.json").read_text())
    for lang in ["eng", "ind"]:
        name = f"ocr/{lang}.traineddata"
        if sha256((ROOT / ".local-models" / name).read_bytes()).hexdigest() != pins[name]:
            raise ValueError("Unexpected OCR asset")
    if not (ROOT / ".local-models/structure/model.safetensors").exists():
        raise FileNotFoundError("Structure model not installed")


def detect(code):
    """Locate table regions on the registered statement pages."""
    py = interpreter()
    if not py:
        raise RuntimeError("No local model interpreter")
    env = dict(
        os.environ, PYTHONPATH=str(ROOT / "src") + os.pathsep + str(ROOT), HF_HUB_OFFLINE="1"
    )
    args = [str(py), "-m", "lab.structure_worker", code, *map(str, SCOPES[code]["pages"])]
    run = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, timeout=100, check=True)
    return json.loads(run.stdout)


def combine(pages):
    """Combine observations while retaining their page references."""
    values = {}
    for metric in METRICS:
        hits = [dict(row[metric], page=n) for n, row in pages.items() if metric in row]
        if len(hits) == 1:
            values[metric] = hits[0]
    status = reconcile(pages)
    ratios = []
    if status == "balanced" and len(values) == len(METRICS):
        for a, b in zip(values["CA"]["values"], values["CL"]["values"], strict=True):
            if Decimal(b) <= 0:
                return values, "invalid denominator", []
            ratios.append(str(round(Decimal(a) / Decimal(b), 3)))
    return values, status, ratios


def statement(code):
    """Build the evidence for a paired financial statement review."""
    start = perf_counter()
    raw = verified(code)
    verify_assets()
    result = detect(code)
    assets = ROOT / ".local-models/ocr"
    timings = []
    pages = {}
    for n in SCOPES[code]["pages"]:
        obs = result["pages"][str(n)]
        with _LOCK:
            with pdf.PdfDocument(raw) as doc:
                page = doc[n - 1]
                obs["native"] = lines(page)
                page.close()
            obs["second"] = ocr(raw, n, assets)
            if not obs["native"]:
                obs["rescan"] = confirmed(scan(raw, n, assets, obs))
        pages[n] = choose(obs)
        timings.append(
            dict(
                page=n,
                source="Text + pixels" if obs["native"] else "Image only",
                vision_ms=obs["ms"],
                first_ocr_ms=obs["second"]["ms"],
                columns=sum(
                    r["score"] >= 0.5 and r["kind"] == "table column" for r in obs["regions"]
                ),
            )
        )
    values, status, ratios = combine(pages)
    if SCOPES[code].get("additional_period"):
        values, status, ratios = {}, "extra period", []
    return dict(
        doc=code,
        source=SOURCES[code],
        scope=SCOPES[code],
        evidence=values,
        identity=status,
        ratios=ratios,
        pages=timings,
        ms=round((perf_counter() - start) * 1000),
        peak_worker_mib=result["peak_mib"],
        use="Manual verification only. Public financial statements, no agreement-specific calculation or decision.",
    )


def note(key, ask):
    """Evaluate a credit note using the caller’s phrase selection function."""
    q = TASKS[key]
    code = q["doc"]
    tasks = [r for r in TASKS.values() if r["doc"] == code]
    with _LOCK:
        idx = indexes(path_for(code), SOURCES[code], tasks)
    return evaluate(enhanced(idx, q), q, ask)

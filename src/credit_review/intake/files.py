"""Keep uploaded bytes outside the registered filing cache and shared model workers."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from .worker import MAX_BYTES


def process(raw, operation="read", page=0, *, digest=None):
    """Use a private worker per action. Never use the original filename as a path."""
    if operation not in ("read", "agreement", "preview", "ocr"):
        raise ValueError("Unknown operation.")
    if not 0 < len(raw) <= MAX_BYTES or not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-4096:]:
        raise ValueError("Choose a complete PDF up to 30 MB.")
    source = sha256(raw).hexdigest()
    if operation in ("preview", "ocr") and source != digest:
        raise ValueError("This page belongs to another document.")
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LANG", "TMPDIR") if k in os.environ}
    env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                str(Path(__file__).with_name("worker.py")),
                operation,
                str(page),
            ],
            input=raw,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
            check=True,
            timeout=45,
        )
        if operation == "preview":
            return result.stdout
        obj = json.loads(result.stdout)
        if operation in ("read", "agreement") and obj["sha256"] != source:
            raise ValueError("Document changed during processing.")
        return obj
    except (subprocess.SubprocessError, OSError, json.JSONDecodeError) as exc:
        if operation == "ocr":
            raise ValueError(
                "OCR unavailable. Check the local OCR assets or inspect the page manually."
            ) from exc
        raise ValueError(
            "Could not read this PDF. Check encryption, page size and the 350-page limit. Try the financial statement section alone."
        ) from exc

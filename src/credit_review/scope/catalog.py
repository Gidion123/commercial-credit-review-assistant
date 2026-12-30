"""Verified PDFs and task metadata. No labels or predictions are used at inference."""

import json
from ..service import ROOT
from ..filings.pages import _LOCK
from ..hybrid.pages import read_all
from .anchors import inventory

DATA = ROOT / "data/scope"
SOURCES = {
    **json.loads((DATA / "sources.json").read_text()),
    **json.loads((DATA / "fresh_sources.json").read_text()),
}
TASKS = [
    q
    for split in ["dev", "blind", "fresh"]
    for q in json.loads((DATA / (split + ".json")).read_text())
]


def path_for(code):
    """Find the registered issuer PDF in the scope collection."""
    return ROOT / ".local-pdfs" / SOURCES[code]["folder"] / (code + ".pdf")


def roster(code):
    """Load the requests associated with one issuer."""
    return [q for q in TASKS if q["doc"] == code]


def read(code):
    """Read the document and prepare candidate evidence."""
    with _LOCK:
        pages = read_all(path_for(code), SOURCES[code])
    return pages, inventory(pages, roster(code))

"""Manually reviewed context for the public demo, separate from detected text."""

from .pages import CATALOG

METRICS = {
    "DSCR": "Debt service coverage",
    "CR": "Current ratio",
    "DER": "Debt to equity",
    "Adj DSCR": "Adjusted debt service coverage",
    "Adj CR": "Adjusted current ratio",
    "Adj DER": "Adjusted debt to equity",
}


def caution(code, term):
    """Flag waiver wording or issuer-specific qualifications for manual review."""
    if term.waiver:
        return (
            "The status cell in this entity row mentions a waiver. Check its scope, test date and signed terms. "
            "It may concern a different ratio in the same row."
        )
    if code == "S01" and term.bank == "CTBC":
        return "The Indonesian and English accounts of compliance differ. Reconcile the originals with a signed certificate."
    if code == "S01":
        return "The issuer reports partial fulfilment. This does not identify which condition was unmet."
    if code == "S02" and term.bank == "CTBC":
        return "The June report refers to December 2025 in the status sentence. Check the applicable test period."
    if code == "S05":
        return "The passage names PPM and RMIP together. Check the facility agreement before assigning this test to either entity."
    if code == "S04" and term.party == "SPN" and term.bank == "OCBC":
        return "The note discusses two different reporting years. Verify the applicable test date and definition."
    return "Check the signed agreement, amendments and financial definitions before testing the reported limit."


def citation(code, term):
    """Link to the physical PDF page containing the clause."""
    return CATALOG[code]["url"] + "#page=" + str(term.page)


def evidence_note(code, term, method):
    """Record the detected phrase, document revision and reading method."""
    meta = CATALOG[code]
    return "\n".join(
        [
            "PUBLIC DISCLOSURE   /   EVIDENCE ONLY",
            f"{meta['issuer']} · {meta['date']} · {meta['edition']}",
            f"{term.bank} · {term.party} · {term.metric} {term.op} {term.value}x",
            f"PDF page {term.page} · {citation(code, term)}",
            "Snapshot SHA-256 " + meta["sha256"],
            "Source text · " + term.phrase,
            "Method · " + method,
            "Reviewer context · " + caution(code, term),
            "No compliance finding, default prediction or credit approval.",
        ]
    )

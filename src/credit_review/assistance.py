"""Narrow clause normalization and reconciliation for the local assistant."""

import json
import re

from .baseline import applicable
from .policy import review

# Match whole terms, including units. Never replace an isolated keyword in a longer exception.
_PATTERNS = {
    "minimum": [
        r"(?:the )?minimum (?:permitted )?(?:annual )?(?:coverage|DSCR|current ratio) (?:is|of)",
        r"(?:(?:coverage|DSCR|current ratio) )?at or above",
        r"(?:rasio pembayaran utang|rasio lancar) paling sedikit",
    ],
    "maximum": [
        r"do not allow (?:leverage|gearing|debt to equity) above",
        r"(?:the )?cap on (?:total debt relative to equity|leverage|gearing) is",
    ],
    "strictly above": [
        r"(?:the borrower must maintain|maintain|coverage|DSCR|current ratio) more than"
    ],
}


def normalize(term):
    """Rewrite familiar whole-clause variants without dropping an inclusive boundary."""
    for keyword, phrases in _PATTERNS.items():
        for phrase in phrases:
            m = re.fullmatch(
                phrase + r"\s+(\d+(?:[.,]\d+)?)\s*(times|×|x|%|kali)\.?", term.strip(), re.I
            )
            if m:
                unit = "x" if m[2].lower() == "kali" else m[2]
                return f"{keyword} {m[1]}{unit}"
    # Avoid losing equality when an unfamiliar expression contains an inclusive operator.
    if re.search(r"\bor (?:above|below)\b", term, re.I):
        return ""
    return term


def prepared(packet):
    """Copy the packet with normalized terms for the independent parser."""
    return dict(packet, clauses=[dict(s, term=normalize(s["term"])) for s in packet["clauses"]])


def verify(packet, bp, raw):
    """Check the three model fields against the selected agreement before calculating."""
    value = json.loads(raw)
    if not (isinstance(value, list) and len(value) == 3 and all(isinstance(x, str) for x in value)):
        raise ValueError("Expected three strings")
    return review(prepared(packet), bp, proposal=value)


def generate(packet, version, worker):
    """Send only a uniquely matched clause to the worker and report any failure."""
    terms = applicable(packet)
    if len(terms) != 1:
        return {"error": "No unique signed term"}
    source = terms[0]
    try:
        return worker.extract(source["ref"], source["term"], version)
    except TimeoutError:
        return {"error": "Local worker busy or timed out"}
    except (RuntimeError, ValueError, OSError):
        return {"error": "Local model unavailable"}


def reconcile(out, trace):
    """Retain explicit fallback provenance. Never commit unverified model text to the note."""
    if trace.get("error"):
        return dict(out, fallback=trace["error"])
    try:
        result = verify(out["packet"], out["request"]["bp"], trace["response"])
    except (ArithmeticError, ValueError, TypeError, KeyError):
        return dict(out, fallback="Model proposal rejected")
    return dict(out, result=result, actual_mode="verified " + trace["mode"], model_ms=trace["ms"])


def extract_checked(packet, version, worker):
    """One optional repair with an alternative prompt, never a relaxed verifier."""
    automatic = version == "Auto"
    first = generate(packet, "E5" if automatic else version, worker)
    if not automatic or first.get("error"):
        return first
    try:
        verify(packet, 0, first["response"])
        return first
    except (ArithmeticError, ValueError, TypeError, KeyError):
        if not review(prepared(packet), 0)["ref"]:
            return first
    retry = generate(packet, "E6", worker)
    retry["prior"] = first
    if "response" in retry:
        for k in ("inputs", "outputs", "ms", "total_ms"):
            retry[k] += first[k]
        retry["cold"] = first["cold"]
        retry["mode"] = "E5 → E6"
    return retry

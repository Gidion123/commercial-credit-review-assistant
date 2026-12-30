"""Re-run a reviewed phrase with one local prompt and compare all returned fields."""

import json
import re
from decimal import Decimal


def localized(phrase):
    """Fixed glossary for E5, identical for all questions. No label or source-specific hints."""
    return (
        'Use Indonesian conventions. "maksimum" or "maksimal" always means "<=". '
        '"minimum" or "minimal" always means ">=". '
        "Change decimal comma to dot. Drop kali and x. "
        'Example: maksimal 3,4 kali means "<=" and "3.4".\n'
        "Actual clause: " + phrase
    )


def matched(raw, ref, op, limit):
    """Compare the proposed interpretation with every required clause field."""
    try:
        a = json.loads(raw)
        return (
            isinstance(a, list)
            and len(a) == 3
            and all(isinstance(x, str) for x in a)
            and a[:2] == [ref, op]
            and bool(re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,6})?", a[2]))
            and Decimal(a[2]) == Decimal(limit)
        )
    except (ValueError, TypeError, ArithmeticError):
        return False


def check_term(worker, finding, version):
    """Run the local reader on the reviewed phrase and report any disagreement."""
    if version not in {"E5", "E6", "E7"}:
        raise ValueError("Unknown experiment")
    ref = f"P{finding.page}"
    phrase = localized(finding.phrase) if version == "E7" else finding.phrase
    try:
        trace = worker.extract(ref, phrase, "E5" if version == "E7" else version)
    except (RuntimeError, TimeoutError, OSError, ValueError):
        return {"version": version, "status": "unavailable"}
    same = matched(trace.get("response"), ref, finding.op, finding.value)
    return dict(trace, version=version, status="matched" if same else "rejected")

"""Separate synthetic contract tests and supervised public-document reviews."""

import json
from hashlib import sha256
from ..service import FACILITIES, LABELS, Selection, analyze
from ..assistance import reconcile, extract_checked
from ..presentation import note, ratio
from ..credit_analysis.brief import facts, render_memo
from ..credit_analysis.review import memo
from ..debt.capacity import stress, historical
from .coverage import SLOTS, coverage
from .reader import PUBLIC, read, content

SYNTH = {fac: k for k, facilities in FACILITIES.items() for fac in facilities}


def new(key):
    """Start an isolated review draft for one registered filing or synthetic facility."""
    if key not in SYNTH and key not in PUBLIC:
        raise ValueError("Unknown file")
    s = dict(
        key=key,
        public=key in PUBLIC,
        bp=50 if key == "ND-1" else 0,
        reading="Auto",
        inputs={},
        comment="",
        visit=[],
        reviewed=False,
    )
    if s["public"]:
        s["case"] = read(key)
        s["lookup"] = None
        s["bp"] = 100
    return s


def contract(s):
    """Apply the current rate assumption and reconcile any cached model reading."""
    req = Selection(case=SYNTH[s["key"]], facility=s["key"], bp=s["bp"])
    out = analyze(req)
    if s.get("trace"):
        out = reconcile(out, s["trace"])
    return out


def model_check(s, worker):
    """Rank public findings or interpret a signed term according to the file type."""
    if s["public"]:
        f = s["case"]["finance"]
        if not facts(f["result"], f["checks"]):
            raise ValueError("No narrative evidence")
        return dict(memo(f, worker), code=s["key"], sha256=f["source"]["sha256"])
    return extract_checked(contract(s)["packet"], s.get("reading", "Auto"), worker)


def scenarios(s):
    """Keep analyst-entered repayments separate from reported repricing exposure."""
    if not s["public"]:
        return None
    d = s["case"]["debt"]
    if not s["case"]["scale"]:
        return None
    params = dict(s["inputs"], bps=s["bp"])
    return dict(
        hypothetical=True,
        inputs=params,
        calculator=stress(d["report"], params),
        reported_split=historical(d["report"], d["details"], s["bp"]),
    )


def followup(s):
    """Return the primary action and all outstanding evidence requests."""
    if not s["public"]:
        r = contract(s)["result"]
        return r["action"], [r["follow"]] + (
            ["Review the next reset and updated cash forecast."]
            if r["stress"] == "shortfall"
            else []
        )
    case = s["case"]
    f = case["finance"]
    issues = []
    if not case["scale"]:
        issues.append("Verify the original statement, reporting years and unit manually.")
    if f["checks"]["state"] != "verified checks":
        issues.append("Reconcile unavailable or inconsistent financial rows against the source.")
    if case["debt"]["coverage"]["unresolved"]:
        issues.append(
            "Reconcile unverified bank and lease categories. A missing line does not imply a zero balance."
        )
    if not case["debt"]["summary"]["due"]:
        issues.append("Request a complete maturity and payment schedule.")
    cards = facts(f["result"], f["checks"])
    if "declined" in cards.get("C", ""):
        issues.append("Investigate weaker operating cash flow and collections.")
    if "declined" in cards.get("P", ""):
        issues.append("Check the cause and persistence of weaker profit.")
    issues.extend(
        [
            "Identify the legal borrower and obtain the executed agreement, amendments and any waiver.",
            "Confirm facility-specific CFADS, payment dates, interest resets and hedges.",
        ]
    )
    return "request", issues


def validate(s):
    """Reject inconsistent source references or invalid assumptions before handoff."""
    if not s["public"]:
        contract(s)
        return
    c = s["case"]
    code = s["key"]
    for part in (
        c,
        c["finance"],
        c["debt"],
        s.get("lookup"),
        s.get("scan"),
        s.get("ai"),
        s.get("ranking"),
    ):
        if part and (
            part.get("code") != code
            or part.get("source", part).get("sha256") != PUBLIC[code]["sha256"]
        ):
            raise ValueError("Mixed case evidence")
    if c["debt"]["coverage"] != coverage(c["debt"]):
        raise ValueError("Inconsistent carrying amounts")
    if c["debt"]["report"].get("scale") and c["debt"]["report"]["scale"] != c["scale"]:
        raise ValueError("Inconsistent scale")
    content(code)
    scenarios(s)


def summary_text(s):
    """Write the analyst memo from the current evidence and scenario."""
    action, items = followup(s)
    if not s["public"]:
        out = contract(s)
        return note(out) + "\n\nNext checks\n" + "\n".join("- " + v for v in items)
    c = s["case"]
    f = c["finance"]
    d = c["debt"]
    result = f["result"]
    text = (s.get("ai") or render_memo(c["code"], result, f["checks"], ""))["text"]
    unit = f"IDR × {c['scale']:,}" if c["scale"] else "Units unverified"
    lines = [
        f"{c['code']} · FY2025 · consolidated · {unit}",
        "Public filing · " + LABELS[action],
        "Contract test withheld. No signed facility supplied.",
        text.split("\n\nSource PDF · ")[0],
    ]
    lines.append("Debt evidence · selected rows only")
    review = d["coverage"]
    if review["unresolved"]:
        lines.append(
            "Unverified on the face of the statement · "
            + ", ".join(SLOTS[k] for k in review["unresolved"])
            + ". Do not assume zero."
        )
    for method, pages in [
        ("Lexical", review["lexical_pages"]),
        ("MiniLM blend", (s.get("ranking") or {}).get("pages", [])),
    ]:
        if pages:
            lines.append(f"{method} maturity leads only · PDF pages " + ", ".join(map(str, pages)))
    for key, r in d["report"]["fields"].items():
        basis = "First year" if key.startswith("due_") else "Reported"
        title = SLOTS.get(key, r["label"])
        if r.get("method"):
            title += " (section context)"
        lines.append(f"{basis} · {title} = {r['value']:,} [p. {r['page']}]")
    for k, r in d["details"].items():
        lines.append(f"{r['label']} = {r['value']:,} [p. {r['page']}]")
    if d["bridge"]:
        b = d["bridge"]
        lines.append(
            f"Reconciled bank subtotal {b['bank']:,} · Banks, bonds and leases {b['total']:,} [p. {b['evidence']['note_long']['page']}]"
        )
    if s.get("scan"):
        lines.append(f"OCR leads on page {s['scan']['page']} excluded from calculations.")
    if s.get("ai"):
        lines.append(
            "Qwen prioritized evidence. Source values and checks are deterministic."
            if s["ai"]["accepted"]
            else "Qwen ordering rejected. Standard evidence order used."
        )
    if s.get("lookup"):
        pages = ", ".join(str(h["page"]) for h in s["lookup"]["hits"])
        lines.append("Unverified search leads · PDF pages " + (pages or "none located"))
    try:
        sc = scenarios(s)
    except ValueError:
        sc = None
        lines.append("Invalid simulation inputs. Correct or clear before export.")
    if sc and "Scenario" in s["visit"]:
        v = sc["calculator"]
        extra = sc["reported_split"]["full_repricing"]
        lines.append(
            f"Hypothetical +{s['bp']} bp · Floating loan rate increase over one year, constant cash and principal"
        )
        if extra is not None:
            lines.append(
                "Full floating repricing before tax and hedging · additional interest " + extra
            )
        if any(s["inputs"].values()):
            lines.append(
                "Assumptions · "
                + ", ".join(k.replace("_", " ") + " " + str(x) for k, x in s["inputs"].items() if x)
            )
            lines.append(
                "DSCR "
                + ratio(v["dscr"])
                + " → "
                + ratio(v["stressed_dscr"])
                + " · Interest coverage "
                + ratio(v["icr"])
                + " → "
                + ratio(v["stressed_icr"])
            )
    else:
        lines.append("Rate scenario not completed.")
    lines += ["Follow-up"] + ["- " + v for v in items] + ["Source · " + c["source"]["url"]]
    return "\n".join(lines)


def package(s):
    """Require a completed review and emit matching memo text and JSON."""
    validate(s)
    if not {"Overview", "Financials", "Terms", "Scenario"} <= set(s["visit"]):
        raise ValueError("Visit each review section first.")
    if not s["reviewed"]:
        raise ValueError("Confirm review of evidence and gaps.")
    action, items = followup(s)
    record = dict(
        version="3.1.0",
        file=s["key"],
        action=action,
        follow_up=items,
        review_only=True,
        confirmed=True,
        comment=s["comment"],
        sections=s["visit"],
        approval=False,
    )
    if s["public"]:
        record.update(
            filing=s["case"],
            scenario=scenarios(s),
            unverified_search=s["lookup"],
            maturity_ranking=s.get("ranking"),
            ai=s.get("ai"),
            ocr_review_only=s.get("scan"),
        )
    else:
        outcome = contract(s)
        outcome.pop("ms", None)
        outcome["packet"].pop("note", None)
        record.update(synthetic=outcome, reading_method=s.get("reading", "Auto"))
    text = (
        summary_text(s)
        + "\n\nAnalyst comment\n"
        + (s["comment"].strip() or "None recorded")
        + "\n\nPrepared for independent review. No approval or transmission."
    )
    record["memo"] = text
    record["memo_sha256"] = sha256(text.encode()).hexdigest()
    return text, json.dumps(record, ensure_ascii=False, indent=2)


def change(s, **kwargs):
    """Revoke confirmation only when a review input actually changes."""
    if any(s.get(k) != v for k, v in kwargs.items()):
        s.update(kwargs)
        s["reviewed"] = False
        s["revision"] = s.get("revision", 0) + 1

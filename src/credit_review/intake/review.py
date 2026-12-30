"""Validate corrections and calculate a review from explicit, page-linked inputs."""

from decimal import Decimal as D
from hashlib import sha256
import json
import re

from credit_review.credit_analysis.brief import facts, priorities
from credit_review.credit_analysis.metrics import ratio
from credit_review.debt.capacity import stress
from .extract import NAMES

SCALES = {1: "Units", 1000: "Thousands", 1000000: "Millions", 1000000000: "Billions"}
RATIOS = {
    "current": "Current ratio",
    "leverage": "Liabilities / equity",
    "margin": "Net profit margin",
    "conversion": "Operating cash / profit",
}
ASSUMPTIONS = {
    "debt": "Total interest-bearing debt",
    "floating": "Unhedged floating debt",
    "principal": "Principal due",
    "cash_interest": "Cash interest due",
    "cfads": "Cash available for debt service",
}


def initial(source):
    """Copy the proposal into an editable draft without touching source evidence."""
    basis = source["basis"] or {}
    rows = {}
    for k in NAMES:
        row = source["fields"].get(k, {})
        rows[k] = [*row.get("values", ["", ""]), str(row.get("page", ""))]
    return dict(
        issuer=source["issuer"],
        year=str(basis.get("years", [""])[0]),
        currency=basis.get("currency"),
        scale=basis.get("scale"),
        scope=basis.get("scope", "Unconfirmed"),
        rows=rows,
    )


def validate(source, draft):
    """Require paired whole amounts and a physical page for every retained figure."""
    year = draft["year"].strip()
    issuer = draft["issuer"].strip()
    if source["kind"] == "Unrecognized document":
        raise ValueError("Upload a financial statement.")
    if not issuer or not re.fullmatch(r"20[0-3][0-9]", year):
        raise ValueError("Confirm the issuer and the four-digit reporting year.")
    if (
        draft["currency"] not in ("IDR", "USD")
        or draft["scale"] not in SCALES
        or draft["scope"] not in ("Consolidated", "Standalone")
    ):
        raise ValueError("Confirm currency, printed units and reporting scope.")
    fields = {}
    for key, label in NAMES.items():
        a, b, page = (s.strip() for s in draft["rows"][key])
        if not (a or b or page):
            continue
        if not (re.fullmatch(r"[0-9]{1,3}", page) and 1 <= int(page) <= source["pages"]):
            raise ValueError(f"{label} needs a valid PDF page.")
        if not all(re.fullmatch(r"-?[0-9]{1,19}", x) for x in (a, b)):
            raise ValueError(
                f"{label} needs two whole amounts. Remove separators and use a minus sign for losses."
            )
        if key in ("TA", "CA", "TL", "CL") and min(int(a), int(b)) < 0:
            raise ValueError(f"Check the sign of {label}.")
        original = source["fields"].get(key, {})
        same = original.get("values") == [a, b] and original.get("page") == int(page)
        fields[key] = dict(
            values=[a, b],
            page=int(page),
            origin="confirmed" if same else "corrected" if original else "manual",
        )
    if not fields:
        raise ValueError("Enter at least one verified pair and its source page.")
    return dict(
        issuer=issuer,
        years=[int(year), int(year) - 1],
        currency=draft["currency"],
        scale=draft["scale"],
        scope=draft["scope"],
        fields=fields,
    )


def assess(record):
    """Block conflicting balances and leave ratios without a positive denominator blank."""
    periods = []
    for j, year in enumerate(record["years"]):
        values = {k: D(v["values"][j]) for k, v in record["fields"].items()}
        full = {"TA", "TL", "EQ"} <= values.keys()
        if full and values["TA"] != values["TL"] + values["EQ"]:
            raise ValueError(
                f"{year} assets do not equal liabilities plus equity. "
                f"Difference in printed units (assets less liabilities and equity) "
                f"{values['TA'] - values['TL'] - values['EQ']:+,}. "
                "Check units, periods and funding categories. If the source itself differs, "
                "leave all three boxes of the disputed row blank and document the discrepancy in the memo."
            )
        for a, b in (("CA", "TA"), ("CL", "TL")):
            if a in values and b in values and values[a] > values[b]:
                raise ValueError(f"Check {year} {NAMES[a].lower()} against {NAMES[b].lower()}.")

        def divide(a, b):
            return ratio(values.get(a), values.get(b))

        periods.append(
            dict(
                year=year,
                balance="Matched" if full else "Incomplete",
                current=divide("CA", "CL"),
                leverage=divide("TL", "EQ"),
                margin=divide("profit", "sales"),
                conversion=divide("cfo", "profit"),
            )
        )
    return periods


def narrative(record, worker=None):
    """Let the local model order vetted sentences without receiving the PDF or user text."""
    cards = facts(record, None)
    mode = "Standard order"
    ms = None
    order = list(cards)
    if cards and worker is not None:
        answer = worker.extract(cards, "B", "credit", timeout=120)
        order, ok = priorities(cards, answer.get("raw", ""))
        mode = "Qwen verified order" if ok else "Rejected model order. Standard order used"
        ms = answer.get("total_ms")
    notes = [cards[k] for k in order]
    for key, label in (("cfo", "Operating cash flow"), ("profit", "Profit")):
        if key in record["fields"]:
            a, b = map(int, record["fields"][key]["values"])
            if a < 0 or a < b:
                notes.append(
                    f"{label} is negative or has weakened. Request a liquidity forecast and review working capital."
                )
    return dict(mode=mode, ms=ms, notes=notes)


def _build(source, agreement, record, summary, inputs, comment):
    """Keep both exports on one evidence snapshot and exclude PDF bytes and OCR text."""
    periods = assess(record)
    calc = stress({"fields": {}}, inputs)
    missing = [NAMES[k] for k in NAMES if k not in record["fields"]]
    docs = [source] + ([agreement] if agreement else [])
    evidence = [
        dict(
            sha256=d["sha256"],
            pages=d["pages"],
            kind=d["kind"],
            leads=[r["page"] for r in d["leads"]],
        )
        for d in docs
    ]
    lines = [
        record["issuer"],
        f"{record['scope']} / FY {record['years'][0]} and {record['years'][1]} / {record['currency']} × {record['scale']:,}",
        "Request evidence. Contract compliance withheld. No credit approval.",
        "Verify borrower, executed terms, facility, reset dates, amendments and waivers.",
        "",
        "Reported figures in printed units",
    ]
    for k, r in record["fields"].items():
        lines.append(
            f"{NAMES[k]}   {int(r['values'][0]):,} / {int(r['values'][1]):,}   [p. {r['page']}, {r['origin']}]"
        )
    lines += [
        "Missing rows   " + (", ".join(missing) or "None"),
        "",
        summary["mode"],
        *summary["notes"],
    ]
    for p in periods:
        lines.append(f"FY {p['year']} balance check   {p['balance']}")
        for k, label in RATIOS.items():
            lines.append(f"{label}   {display(k, p[k])}")
    lines += [
        "",
        "Annual scenario only. Constant principal and cash, full repricing of entered floating debt.",
        f"Loan rate increase   +{inputs['bps']} bp",
    ]
    lines.extend(f"{label}   {inputs[k]}" for k, label in ASSUMPTIONS.items() if inputs.get(k))
    lines.extend(
        [
            f"Additional interest   {calc['increment'] or 'Withheld'}",
            f"Assumed DSCR   {display('dscr', calc['dscr'])} to {display('dscr', calc['stressed_dscr'])}",
        ]
    )
    for i, d in enumerate(evidence):
        lines.extend(
            [
                "",
                "Agreement" if i else "Statement",
                d["sha256"],
                "Unverified search leads on PDF pages "
                + (", ".join(map(str, d["leads"])) or "none"),
            ]
        )
    lines.extend(["", "Analyst comment", comment.strip() or "None recorded"])
    text = "\n".join(lines)
    obj = dict(
        version="3.1.0",
        approval=False,
        confirmed=False,
        contract_test=False,
        sources=evidence,
        original=initial(source),
        verified=record,
        ratios=periods,
        summary=summary,
        assumptions=inputs,
        scenario=calc,
        comment=comment,
        memo=text,
        memo_sha256=sha256(text.encode()).hexdigest(),
    )
    return text, obj


def preview(*args):
    """Show the exact memo text before confirmation."""
    return _build(*args)[0]


def package(*args, confirmed):
    """Release both copies only after the reviewer confirms this version."""
    if not confirmed:
        raise ValueError("Confirm the review first.")
    text, obj = _build(*args)
    obj["confirmed"] = True
    return text, json.dumps(obj, indent=2, ensure_ascii=False)


def display(key, value):
    """Show percentages only for profit margin and retain missing values explicitly."""
    if value is None:
        return "Withheld"
    return f"{D(value):.1%}" if key == "margin" else f"{D(value):.3f}×"

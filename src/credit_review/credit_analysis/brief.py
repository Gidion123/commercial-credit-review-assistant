"""Qwen chooses emphasis. Only approved evidence sentences can be rendered."""

import re


def facts(record, assessment):
    """Build a list of supported findings from the completed checks."""
    cards = {}

    def add(key, code, description):
        """Attach a stable identifier and source code to each finding."""
        if key not in record["fields"]:
            return
        row = record["fields"][key]
        a, b = map(int, row["values"])
        trend = "increased" if a > b else "declined" if a < b else "was unchanged"
        cards[code] = f"{description} {trend} from {b:,} to {a:,} [p. {row['page']}]."

    add("sales", "R", "Revenue")
    add("profit", "P", "Net profit")
    add("cfo", "C", "Operating cash flow")
    add("closing", "B", "Closing cash")
    return cards


def priorities(cards, raw):
    """Validate the proposed ordering against the available finding IDs."""
    order = re.findall("[RPCB]", raw)
    valid = (
        bool(re.fullmatch(r"[RPCB](?:,[RPCB])*", raw))
        and len(order) == len(cards)
        and set(order) == set(cards)
    )
    return (order if valid else list(cards)), valid


def render_memo(code, record, audit, raw):
    """Use approved sentences even when the model proposes their order."""
    cards = facts(record, audit)
    if not cards:
        return dict(
            text="Insufficient evidence. Request the primary financial statements.", accepted=False
        )
    order, valid = priorities(cards, raw)
    target = next((c for c in "CP" if "declined" in cards.get(c, "")), None)
    override = bool(target and order[0] != target)
    if override:
        order.remove(target)
        order.insert(0, target)
    basis = record["basis"]
    title = f"{code} · FY {basis['years'][0]} versus {basis['years'][1]} · {basis['currency']} × {basis['scale']:,}"
    issues = [
        str(year) + " — " + k + " (" + v + ")"
        for year, p in zip(basis["years"], audit["periods"])
        for k, v in p["checks"].items()
        if v != "match"
    ]
    missing = ", ".join(audit["missing"])
    notes = [
        "Review pending"
        if audit["state"] == "manual review"
        else "Selected statement checks matched"
    ]
    if any(h.get("marked") for h in record.get("headers", {}).values()):
        notes.append("Check the comparative column footnotes before interpreting trends.")
    if "C" in cards and "P" in cards:
        cash_down = "declined" in cards["C"]
        profit_down = "declined" in cards["P"]
        if cash_down and not profit_down:
            notes.append(
                "Operating cash weakened while profit held up. Review receivables, inventory and payment timing before relying on earnings for debt service."
            )
        if profit_down and not cash_down:
            notes.append(
                "Profit weakened while operating cash held up. Verify whether collections and working capital movements are repeatable."
            )
        if profit_down and cash_down:
            notes.append(
                "Both profit and operating cash weakened. Request a current liquidity forecast and the debt maturity schedule."
            )
    if issues:
        notes.extend(issues)
    if missing:
        notes.append("Missing fields — " + missing)
    return dict(
        text="\n\n".join(
            [
                title,
                *notes,
                *[cards[k] for k in order],
                "Confirm facility scope, signed definitions and scheduled debt service before any covenant test. Analyst review required.",
            ]
        ),
        accepted=valid,
        adjusted=override,
    )

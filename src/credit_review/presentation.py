"""Human-readable review note built from verified fields only."""

from decimal import Decimal

from .service import LABELS


def ratio(n, signed=False):
    """Format a ratio for display after the decision has been made."""
    return "Withheld" if n is None else format(Decimal(n), "+.3f" if signed else ".3f") + "×"


def note(out):
    """Summarize the current finding separately from any assumed rate change."""
    d, r = out["packet"], out["result"]
    s = next(x for x in d["clauses"] if x["ref"] == r["ref"])
    lines = [
        "COMMERCIAL CREDIT REVIEW   /   SYNTHETIC   /   ANALYST CONFIRMATION REQUIRED",
        d["borrower"] + "  |  " + d["lender"] + "  |  " + d["facility"],
        "Test " + d["test"] + "  |  Reviewed as of " + d["review"],
        "Current action: " + LABELS[r["action"]],
        r["follow"],
        f"{s['ref']} • {s['term']}  |  {s['formula']}",
        f"F1 • {d['facts']['borrower']} / {d['facts']['scope']} / {d['facts']['units']}",
        "DSCR: " + ratio(r["actual"]) + "  |  Margin: " + ratio(r.get("margin"), True),
    ]
    if r["actual"]:
        lines.append("Cash / service: " + r["numerator"] + " / " + r["denominator"])
    if r.get("projected"):
        lines.append(
            f"R1 • Scenario +{out['request']['bp']} bp: {ratio(r['projected'])} ({r['stress']})"
        )
        pricing = d["pricing"]
        lines.append(
            f"Loan rate {Decimal(pricing['percent']):.2f}% to {Decimal(r['rate']):.2f}% "
            f"for {pricing['months']} months. Additional interest {r['extra']} {d['facts']['units']}. "
            "Assumes immediate repricing, constant balance, cash and principal."
        )
        lines.append(
            "Projected cash margin in IDR million: "
            + r["projected_cash_margin"]
            + " against the signed minimum. The current finding is unchanged."
        )
    else:
        lines.append("Rate scenario unavailable. Confirm pricing terms and matched inputs.")
    method = out["actual_mode"]
    if "model_ms" in out:
        method += (
            f" · Qwen3-VL-2B-Instruct · {out['model_ms']} ms · {r['ref']} {r['op']} {r['limit']}x"
        )
    if out["fallback"]:
        method += " · " + out["fallback"]
    lines.append(
        "Method: "
        + method
        + ". This note covers one obligation. No credit approval or default assessment."
    )
    return "\n".join(lines)

"""Bounded Indonesian clause grammar and issuer layout profiles from notebook 06."""

import re

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    """Keep a detected covenant with its page and lender context."""

    page: int
    bank: str
    party: str
    metric: str
    phrase: str
    op: str
    value: str
    waiver: bool


# A value must have a local direction, a named metric and a multiple unit.
RATIO = re.compile(
    r"(?:(?P<before>maksimum|minimum) )?"
    r"(?P<adj>adjusted )?"
    r"(?P<metric>debt (?:to )?service (?:cover(?:age)?|capability)(?: ratio)?(?: \(DSCR\))?|DSCR|debt[ -](?:to[ -])?equity ratio(?: \(DER\))?|DER|current ratio(?: \(CR\))?|rasio lancar)"
    r"(?P<after> yang disesuaikan)? (?:(?P<direction>minimal|minimum|maksimal|maksimum) )?"
    r"(?:sebesar )?(?P<value>\d+(?:[.,]\d+)?) *(?:kali|x)\b",
    re.I,
)
HEADER = re.compile(
    r"\bPT (?:Bank )?(OCBC NISP|CTBC Indonesia|Central Asia|Resona Perdania|Permata)(?: Tbk)?\b",
    re.I,
)
BANK_NAMES = {
    "ocbc nisp": "OCBC",
    "ctbc indonesia": "CTBC",
    "central asia": "BCA",
    "permata": "Permata",
    "resona perdania": "Resona",
}


def sections(text, layout):
    """Split the disclosure at issuer-specific section boundaries."""
    if layout == "narrative":
        # Constrain the narrative to the explicit joint restriction. Never infer a separate obligor.
        block = re.search(
            r"PPM dan RMIP adalah.{0,400}?Syarat dan pembatasan atas fasilitas kredit dari PT Bank OCBC NISP Tbk (.+?)PPM dan RMIP telah",
            text,
            re.I,
        )
        if block:
            yield "OCBC", "PPM and RMIP", block[1]
        return
    if layout == "table":
        if "Financial ratio covenant" not in text:
            return
        text = text.split("Financial ratio covenant", 1)[1]
    heads = list(HEADER.finditer(text))
    for i, h in enumerate(heads):
        bank = BANK_NAMES[h[1].lower()]
        block = text[h.end() : heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        if layout == "table":
            rows = list(re.finditer(r"\bPT ([A-Za-z ]{3,55}?)(?: Tbk)? - ", block))
            for j, row in enumerate(rows):
                yield (
                    bank,
                    row[1],
                    block[row.end() : rows[j + 1].start() if j + 1 < len(rows) else len(block)],
                )
        else:
            if "Entitas Anak" in block and "SPN" not in block:
                continue
            yield bank, "SPN" if re.search(r"\bSPN\b", block) else "Company", block


def scan(pages, layout):
    """Find numeric conditions in the requested disclosure text."""
    findings = []
    for item in pages:
        for bank, party, block in sections(item["source"], layout):
            for m in RATIO.finditer(block):
                direction = m["direction"] or m["before"]
                if not direction or (m["direction"] and m["before"]):
                    continue
                label = m["metric"].lower()
                key = (
                    "DSCR"
                    if "service" in label or label == "dscr"
                    else "DER"
                    if "equity" in label or label == "der"
                    else "CR"
                )
                if m["adj"] or m["after"]:
                    key = "Adj " + key
                findings.append(
                    Finding(
                        item["page"],
                        bank,
                        party,
                        key,
                        m[0],
                        ">=" if direction.lower().startswith("min") else "<=",
                        m["value"].replace(",", "."),
                        bool(re.search(r"pelepasan|waiver", block, re.I)),
                    )
                )
    return findings


def choose(findings, bank, party, metric):
    """Select a matching condition only when the source supports it."""
    hits = [f for f in findings if (f.bank, f.party, f.metric) == (bank, party, metric)]
    return hits[0] if len(hits) == 1 else None

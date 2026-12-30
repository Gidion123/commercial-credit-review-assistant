"""Extra scope checks for refinance language and numbered loan subsections."""

import re
from credit_review.layout.reader import read_cells, lanes, trace, stream
from credit_review.layout.structured import scoped, extract, choices_for
from credit_review.layout.tables import box


TITLE = re.compile(
    r"^(?:kredit investasi|investment credit|investment loan|kredit modal kerja|working capital loan) +(\d+)(?: *\((?:lanjutan|continued)\))?$",
    re.I,
)
SETTLED = re.compile(
    r"mengambil alih dan melunasi|take over and (?:repay|settle|pay off)|refinanc(?:e|ing) (?:the )?(?:old|previous|existing)",
    re.I,
)


def changed(rows):
    """Detect a change of facility in the surrounding disclosure."""
    new = []
    for i, r in enumerate(rows):
        s = r["text"]
        if (
            i
            and SETTLED.search(rows[i - 1]["text"])
            and not re.match(r"^PT Bank", s, re.I)
            and re.search(r"Bank", s, re.I)
        ):
            s = ""
        s = re.sub(
            r"\b(?:debt to equity ratio|debt service coverage ratio|current ratio)\)",
            lambda m: m[0][:-1],
            s,
            flags=re.I,
        )
        s = re.sub(r"\bmaksimum sebesar\b", "maksimal sebesar", s, flags=re.I)
        s = re.sub(r"\bsebesar lebih dari\b", "lebih besar dari", s, flags=re.I)
        s = re.sub(r"\bCompanies are required\b", "The Company is required", s, flags=re.I)
        new.append(dict(r, text=s))
    return new


def numbered(history, term):
    """Find the numbered loan section governing a candidate clause."""
    rows = [r for _, _, r in history[: term["index"] + 1]]
    titles = [(i, m[1]) for i, r in enumerate(rows) if (m := TITLE.fullmatch(r["text"]))]
    if not titles:
        return
    i, num = titles[-1]
    if any(re.match(r"^(?:PT )?Bank ", r["text"]) for r in rows[i + 1 :]):
        return
    heading = rows[i]
    result = dict(number=num, heading=heading)
    for j, other in reversed(titles):
        if other != num:
            break
        section = [r for r in rows[j : j + 4] if r["page"] == rows[j]["page"]]
        text = " ".join(r["text"] for r in section)
        m = re.search(r"perjanjian kredit investasi No\. +([A-Z0-9./-]+/\d{4})\b", text, re.I)
        if m:
            result["intro"] = dict(
                page=rows[j]["page"],
                text=text,
                bounds=box([r["bounds"] for r in section]),
                reference=m[1],
            )
            break
    return result


def indexes(path, meta, qs):
    """Build the page and section context needed for the requested facilities."""
    old = extract(path, meta, qs)
    physical = read_cells(path, meta)
    streams = {}
    for n, cells in physical.items():
        if n in old[1]:
            continue
        sides = lanes(cells)
        # A detached No. belongs to the left clause if the other lane begins further right.
        if "left" in sides and any(v[4] == "No." and 510 < v[0] < 540 for v in cells):
            if not any(r.get("table") for r in sides["left"]):
                sides = {
                    "left": stream(
                        [v for v in cells if 105 <= v[1] < 940 and (v[0] + v[2]) / 2 < 540]
                    ),
                    "right": stream(
                        [v for v in cells if 105 <= v[1] < 940 and (v[0] + v[2]) / 2 >= 540]
                    ),
                }
        # Restrict to credit note disclosures. Subsequent events require separate date review.
        breaks = [
            c[1] for c in cells if re.search("PERISTIWA SETELAH PERIODE|SUBSEQUENT EVENTS", c[4])
        ]
        if breaks:
            sides = {
                k: [r for r in v if r["bounds"][1] < min(breaks) - 2] for k, v in sides.items()
            }
        streams[n] = sides
    enriched = {
        n: {lane: changed(rows) for lane, rows in sides.items()} for n, sides in streams.items()
    }
    return old, trace(enriched, qs), streams


def enhanced(index, q):
    """Apply refinance and subsection checks to an existing candidate."""
    old, found, streams = index
    items = choices_for(([], old[1]), q) if not q.get("facility") else []
    for t, h in found:
        x = scoped(t, h, q)
        if not x:
            continue
        title = numbered(h, t)
        if q.get("facility") and (not title or title["number"] != q["facility"]):
            continue
        if title:
            x["facility"] = title
        rows = streams[t["page"]][t["lane"]]
        x["text"] = " ".join(
            r["text"] for r in rows[t["row"] :] if r["bounds"][1] <= t["bounds"][3]
        )
        items.append(x)
    return items

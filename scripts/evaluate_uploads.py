"""Score saved predictions or rerun the production worker on locally supplied test PDFs."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def load(relative):
    return json.loads((ROOT / relative).read_text())


def score(outputs, group, method="fields"):
    """Require both signed amounts and the PDF page. Score missing and incorrect separately."""
    sources = load("data/intake/sources.json")
    cases = {k.split("_")[0]: k for k, v in sources.items() if v["group"] == group}
    with (ROOT / "data/intake/gold.csv").open() as file:
        labels = [v for v in csv.DictReader(file) if v["issuer"] in cases]
    if len(labels) != 8 * len(cases):
        raise ValueError("Incomplete reference grid")
    hits = emitted = available = absent_held = 0
    missed = []
    for label in labels:
        issuer, key = label["issuer"], label["key"]
        case = cases[issuer]
        doc = outputs[case]
        if doc.get("sha256", sources[case]["sha256"]) != sources[case]["sha256"]:
            raise ValueError("Unexpected PDF revision")
        row = doc[method].get(key)
        available += bool(label["page"])
        emitted += bool(row)
        if not label["page"] and not row:
            absent_held += 1
            continue
        if (
            row
            and row["values"] == [label["current"], label["prior"]]
            and str(row["page"]) == label["page"]
        ):
            hits += 1
        else:
            missed.append(f"{issuer} {key}")
    times = [outputs[case]["ms"] for case in cases.values() if outputs[case].get("ms") is not None]
    return dict(
        correct=hits,
        emitted=emitted,
        available=available,
        absent_held=absent_held,
        precision=round(hits / emitted, 4) if emitted else None,
        recall=round(hits / available, 4),
        median_ms=median(times) if times else None,
        missed=missed,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--folder",
        type=Path,
        help="Directory of original PDFs named as in the manifest, e.g. HOKI_2025.pdf",
    )
    args = parser.parse_args()
    if args.folder:
        from credit_review.intake.files import process

        outputs = {}
        for k, meta in load("data/intake/sources.json").items():
            if meta["group"] != "fresh":
                continue
            raw = (args.folder / (k + ".pdf")).read_bytes()
            if sha256(raw).hexdigest() != meta["sha256"]:
                raise ValueError("Unexpected PDF revision for " + k)
            outputs[k] = process(raw)
        print("Fresh files, live replay", score(outputs, "fresh"))
        return
    for name in ("first", "replay", "fresh"):
        group = "fresh" if name == "fresh" else "holdout"
        outputs = load("reports/intake/" + name + ".json")
        for method in ("baseline", "fields"):
            print(name, method, score(outputs, group, method))


if __name__ == "__main__":
    main()

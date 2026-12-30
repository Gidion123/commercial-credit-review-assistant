"""Read a detected accounting cell at multiple scales. Preserve every attempt."""

import numpy as np
from PIL import Image, ImageOps
from credit_review.hybrid.ocr import bitmap
from .guarded import center, box, amount, identify


def regions(obs):
    # Require two non-overlapping amount columns, bracketed by note and translation columns.
    """Locate the amount bands to be read again at higher resolution."""
    headings = sorted(
        r["bounds"] for r in obs["regions"] if r["kind"] == "table column" and r["score"] >= 0.90
    )
    if len(headings) != 5:
        return {}
    left, right = headings[2:4]
    if left[2] > right[0] + 3:
        return {}
    cells = obs["second"]["words"]
    proposals = {}
    for v in cells:
        if v[0] > 360 or v[4].lower() not in ("total", "jumlah", "pendek"):
            continue
        y = center(v)
        group = [a for a in cells if abs(center(a) - y) <= 5 and a[3] - a[1] > 2]
        label = [a for a in group if a[0] < 370]
        field = identify(sorted(label))
        if v[4].lower() == "pendek":
            prev = [a for a in cells if a[0] < 370 and 6 < y - center(a) < 19]
            if "liabilitas jangka" in " ".join(a[4].lower() for a in sorted(prev)):
                field = "CL"
                label.extend(prev)
        if not field:
            continue
        if field == "TA" and any("tidak" in c[4].lower() for c in group):
            continue
        if not any(
            b["kind"] == "table row" and b["bounds"][1] - 3 <= y <= b["bounds"][3] + 3
            for b in obs["regions"]
        ):
            continue
        bands = []
        for c in [left, right]:
            # Restrict the cell crop to a single baseline.
            bands.append([c[0], int(y - 7), c[2], int(y + 6)])
        proposals.setdefault(field, []).append(
            dict(boxes=bands, bounds=box([*label, *bands]), regions=[left, right], votes=[])
        )
    return {k: v[0] for k, v in proposals.items() if len(v) == 1}


def read_crop(image, bounds, api):
    """Read a single image region using the supplied OCR engine."""
    w, h = image.size
    crop = image.crop(tuple(round(v * s / 1000) for v, s in zip(bounds, [w, h, w, h])))
    a = np.asarray(crop.convert("L")).copy()
    ink = a < 170
    mask = ink.sum(axis=1) > max(2, a.shape[1] * 0.025)
    # Keep the tallest continuous band of ink, including signs and decimal points.
    spans = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
    if not len(spans):
        return ""
    start, stop = max(spans, key=lambda t: t[1] - t[0])
    if stop - start < len(a) * 0.32:
        return ""
    a = a[max(0, start - 1) : stop + 1]
    clean = ImageOps.expand(Image.fromarray(a), border=16, fill=255)
    api.SetImage(clean)
    return api.GetUTF8Text().strip()


def scan(raw, n, assets, obs):
    """Collect independent readings of the same cells at multiple scales."""
    from tesserocr import PyTessBaseAPI, PSM

    groups = regions(obs)
    if not groups:
        return {}
    with PyTessBaseAPI(path=str(assets), lang="eng", psm=PSM.SINGLE_LINE) as api:
        api.SetVariable("tessedit_char_whitelist", "0123456789.,()-")
        for dpi in (310, 410, 520):
            image = bitmap(raw, n, dpi)
            for g in groups.values():
                g["votes"].append([read_crop(image, b, api) for b in g["boxes"]])
    return groups


def confirmed(groups):
    """Retain amounts supported by consistent repeat readings."""
    results = {}
    for name, g in groups.items():
        votes = g["votes"]
        best = max(votes, key=votes.count)
        if votes.count(best) < 2 or not all(amount(a) is not None for a in best):
            continue
        results[name] = dict(
            **g,
            values=[amount(a) for a in best],
            raw=best,
            method="TATR + repeated OCR",
            agreement=False,
        )
    return results

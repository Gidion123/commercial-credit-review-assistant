"""Produce boxes from original pixels without consulting any reference values."""

import time
import numpy as np
from PIL import Image
from credit_review.hybrid.ocr import bitmap


def ocr(raw, n, assets, dpi=260):
    """Read word boxes from the specified PDF page at the requested resolution."""
    from tesserocr import PyTessBaseAPI, PSM

    start = time.perf_counter()
    image = bitmap(raw, n, dpi).convert("L")
    a = np.asarray(image).copy()
    w = image.width
    # Remove long horizontal rules that touch descenders on financial totals.
    for y in np.flatnonzero((a < 155).sum(axis=1) > w * 0.045):
        starts = np.flatnonzero(np.diff(np.r_[False, a[y] < 155, False]))
        for left, right in starts.reshape(-1, 2):
            if right - left > w * 0.045:
                a[y, left:right] = 255
    image = Image.fromarray(a)
    w, h = image.size
    words = []
    with PyTessBaseAPI(path=str(assets), lang="ind+eng", psm=PSM.SINGLE_BLOCK) as api:
        api.SetImage(image)
        api.SetSourceResolution(dpi)
        for line in api.GetTSVText(0).splitlines():
            fields = line.split("\t", 11)
            if len(fields) != 12 or fields[0] != "5" or not fields[11].strip():
                continue
            x, y, r, b = map(int, fields[6:10])
            words.append(
                [
                    round(x * 1000 / w),
                    round(y * 1000 / h),
                    round((x + r) * 1000 / w),
                    round((y + b) * 1000 / h),
                    fields[11].strip(),
                    round(float(fields[10])),
                ]
            )
    return {"words": words, "ms": round((time.perf_counter() - start) * 1000)}

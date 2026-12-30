"""Rebuild text lines from positioned PDF characters."""

import re
from ctypes import c_double, byref
from pypdfium2 import raw


def lines(page):
    """Reconstruct positioned text lines from a PDF page."""
    width, height = page.get_size()
    tp = page.get_textpage()
    boxes = [c_double() for _ in range(4)]
    args = [byref(x) for x in boxes]
    words = []
    word = []

    def finish():
        """Flush the buffered characters when a line ends."""
        if word:
            words.append(
                (
                    min(c[0] for c in word),
                    max(c[1] for c in word),
                    min(c[2] for c in word),
                    max(c[3] for c in word),
                    "".join(c[4] for c in word),
                )
            )
            word.clear()

    for i in range(tp.count_chars()):
        char = chr(raw.FPDFText_GetUnicode(tp, i))
        if char.isspace() or ord(char) < 32:
            finish()
            continue
        if not raw.FPDFText_GetCharBox(tp, i, *args):
            continue
        x, r, b, t = [c.value for c in boxes]
        if word and (
            x - word[-1][1] > 3 or x < word[-1][0] - 1 or abs((height - b) - word[-1][3]) > 4
        ):
            finish()
        word.append((x, r, height - t, height - b, char))
    finish()
    tp.close()
    rows = []
    for w in sorted(words, key=lambda w: (w[2] + w[3]) / 2):
        mid = (w[2] + w[3]) / 2
        if not rows or mid - rows[-1][0] > max(2.05, min(4.5, (w[3] - w[2]) * 0.56)):
            rows.append([mid, []])
        rows[-1][1].append(w)
    result = []
    for mid, items in rows:
        parts = []
        for x, r, y, b, s in sorted(items):
            if not parts or (x - parts[-1][2]) > max(6, (b - y) * 1.35):
                parts.append([x, y, r, b, s])
            else:
                a = parts[-1]
                a[1] = min(a[1], y)
                a[2] = max(a[2], r)
                a[3] = max(a[3], b)
                a[4] += ("" if re.match(r"^[.,;)]", s) else " ") + s
        result.extend(
            [
                [
                    round(1000 * x / width),
                    round(1000 * y / height),
                    round(1000 * r / width),
                    round(1000 * b / height),
                    s,
                ]
                for x, y, r, b, s in parts
            ]
        )
    return result

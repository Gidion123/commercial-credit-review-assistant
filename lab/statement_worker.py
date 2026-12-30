"""Contrast bilingual statement headings against competing financial page types."""

import json
import sys
from time import perf_counter
from credit_review.hybrid.encoder import Encoder

ANCHORS = [
    "Laporan posisi keuangan konsolidasian aset lancar jumlah aset liabilitas ekuitas",
    "Consolidated statements of financial position total assets current liabilities total equity",
    "Notes to the consolidated financial statements significant accounting policies",
    "Catatan atas laporan keuangan konsolidasian ikhtisar kebijakan akuntansi",
    "Consolidated statements of cash flows profit or loss changes in equity",
    "Daftar isi laporan auditor independen table of contents independent auditor report",
]


def classify(model, inputs):
    """Score candidate pages for their statement role."""
    t = perf_counter()
    v = model.encode(ANCHORS + inputs)
    scores = v[len(ANCHORS) :] @ v[: len(ANCHORS)].T
    return dict(
        margins=[round(float(max(s[:2]) - max(s[2:])), 5) for s in scores],
        ms=round(1000 * (perf_counter() - t)),
    )


if __name__ == "__main__":
    model = Encoder()
    for line in sys.stdin:
        args = json.loads(line)
        print(json.dumps(classify(model, args[0])), flush=True)

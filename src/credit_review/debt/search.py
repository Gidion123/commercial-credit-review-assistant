"""Find explicit contractual cash-flow tables and rate disclosures."""

import re
import pypdfium2 as pdf
from credit_review.filings.pages import _LOCK

QUERY = [
    "Kontraktual jatuh tempo liabilitas keuangan kurang dari satu tahun pokok dan bunga",
    "Contractual maturity of financial liabilities undiscounted cash flows within one year",
]


def candidates(raw):
    """Locate disclosures about contractual cash flows and repricing."""
    notes = []
    rates = []
    expenses = []
    with _LOCK, pdf.PdfDocument(raw) as doc:
        for n, page in enumerate(doc, 1):
            t = page.get_textpage()
            text = t.get_text_bounded()
            t.close()
            page.close()
            s = " ".join(text.lower().split())

            def clip(hit):
                """Trim the passage while preserving its evidence for review."""
                return s[max(hit.start() - 75, 0) : hit.end() + 160]

            for tag, pat in [
                (
                    "Floating",
                    "floating (?:interest|rate)|variable.rate (?:bank|loan|debt|borrowing)|suku bunga (?:variabel|mengambang)|bunga mengambang",
                ),
                (
                    "Fixed",
                    "fixed (?:interest |rate )?(?:rate|loans|borrowings)|suku bunga tetap|bunga tetap",
                ),
            ]:
                hit = re.search(pat, s)
                if hit and re.search("pinjaman|loan|debt|utang bank|borrowings", clip(hit)):
                    rates.append(dict(page=n, signal=tag, excerpt=clip(hit)))
            if re.search(
                "beban bunga (?:atas|dari) (?:pinjaman|utang bank|hutang bank)|interest expense on (?:bank |loans)",
                s,
            ):
                expenses.append(n)
            pats = [
                "profil jatuh tempo|contractual maturit|maturity (?:profile|analysis)|jatuh tempo kontraktual|undiscounted|tidak didiskonto",
                "liquidity risk|risiko likuiditas",
                "financial liabilities|liabilitas keuangan",
                r"1 tahun|satu tahun|1 year|one year",
                "utang bank|pinjaman bank|bank loan|liabilitas sewa",
                "2025",
                "imbalan pasti|defined benefit|post.employment benefit",
            ]
            hits = [re.search(p, s) for p in pats]
            if (hits[0] or hits[1] or hits[3] and hits[4]) and len(
                re.findall(r"\d[.,]\d{3}", s)
            ) >= 3:
                score = sum(w for h, w in zip(hits, [4, 1, 1, 2, 2, 1, -3]) if h)
                notes.append(dict(page=n, lex=score, excerpt=clip(next(h for h in hits if h))))
    return dict(notes=sorted(notes, key=lambda r: -r["lex"])[:8], rates=rates, expenses=expenses)


def rank(notes, scores=None):
    """Order candidate notes with optional model scores."""
    if scores is None:
        scores = [0] * len(notes)
    return sorted(
        [
            dict(x, semantic=v, score=round(x["lex"] + 6 * v, 4))
            for x, v in zip(notes, scores, strict=True)
        ],
        key=lambda r: -r["score"],
    )

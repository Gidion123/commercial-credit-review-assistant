"""Page inventory and statement retrieval over an entire registered filing."""

import re
from hashlib import sha256
import pypdfium2 as pdf
from credit_review.filings.pages import _LOCK
from credit_review.advanced.ocr import ocr
from credit_review.layout.lines import lines

TITLE = r"posisi keuangan|financial position|balance sheets?|\bneraca\b"
TOPIC = r"aset|liabilitas|ekuitas|assets|liabilities|equity"
NUMBER = r"\b[0-9]{1,3}(?:[., ][0-9]{3})+\b"


def normalize(s):
    """Normalize text for bilingual page search."""
    return " ".join(s.lower().split())


def features(n, text, source):
    """Describe title matches, numeric density and statement cues on one page."""
    s = normalize(text)
    header = s[:1100]
    title = bool(re.search(TITLE, header))
    scope = bool(re.search("konsolidasi|consolidated", header))
    notes = bool(
        re.search(
            r"catatan atas laporan posisi|notes to (?:the )?consolidated financial statements|catatan atas laporan keuangan konsolidasian untuk|daftar isi|table of contents|informasi tambahan|supplementary information|parent entity only",
            header,
        )
    )
    nums = len(re.findall(NUMBER, s))
    hits = len(re.findall(r"(?:total|jumlah) (?:current )?(?:" + TOPIC + ")", s))
    score = 4 * title + scope + min(2, hits) + min(2, nums // 6) - 4 * notes
    return dict(
        page=n,
        chars=len(s),
        title=title,
        scope=scope,
        notes=notes,
        numbers=nums,
        hits=hits,
        lex=score,
        source=source,
        header=header,
    )


def inventory(raw, digest, assets):
    """Inventory the filing and identify pages needing a second reading."""
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected source revision")
    pages = []
    with _LOCK, pdf.PdfDocument(raw) as doc:
        for j in range(len(doc)):
            p = doc[j]
            tp = p.get_textpage()
            s = tp.get_text_bounded()
            tp.close()
            p.close()
            pages.append(features(j + 1, s, "native"))
    # When no usable native statement is found, inspect sparse front matter with OCR.
    if not any(p["title"] and p["numbers"] >= 6 and p["hits"] for p in pages):
        for j, p in enumerate(pages[:25]):
            if p["chars"] < 160:
                with _LOCK:
                    words = ocr(raw, j + 1, assets, 175)["words"]
                pages[j] = features(j + 1, " ".join(w[4] for w in words), "ocr")
    return pages


def boxes(raw, n, assets, source):
    """Return positioned words from the selected text source."""
    with _LOCK:
        if source == "ocr":
            return ocr(raw, n, assets, 260)["words"]
        with pdf.PdfDocument(raw) as doc:
            p = doc[n - 1]
            result = lines(p)
            p.close()
            return result

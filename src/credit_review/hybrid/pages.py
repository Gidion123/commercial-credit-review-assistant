"""Index physical PDF pages and preserve passage offsets for citations."""

import pypdfium2 as pdf
import hashlib


def read_all(path, meta):
    """Verify the document and return text in physical page order."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise ValueError("Unreviewed source revision")
    result = []
    with pdf.PdfDocument(raw) as doc:
        for p in doc:
            tp = p.get_textpage()
            result.append(" ".join(tp.get_text_bounded().replace("\x02", " ").split()))
            tp.close()
            p.close()
    return result


def windows(pages):
    """Create searchable passages while retaining their page positions."""
    result = []
    for n, text in enumerate(pages, 1):
        words = text.split()
        for offset in range(0, len(words), 52):
            part = words[offset : offset + 76]
            result.append(dict(page=n, offset=offset, text=" ".join(part)))
            if offset + 76 >= len(words):
                break
    return result


def excerpt(pages, window):
    """Recover the original passage for a selected search window."""
    n = window["page"]
    i = window["offset"]
    return " ".join(pages[n - 1].split()[max(0, i - 24) : i + 100])

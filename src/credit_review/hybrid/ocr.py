"""Render sparse pages and measure OCR errors on reviewed excerpts."""

import pypdfium2 as pdf


def recognize(image, assets):
    """Read the page image with local OCR assets."""
    from tesserocr import PyTessBaseAPI, PSM

    with PyTessBaseAPI(path=str(assets), lang="ind+eng", psm=PSM.AUTO) as api:
        api.SetImage(image)
        return api.GetUTF8Text()


def bitmap(content, n, dpi):
    """Render the requested page at a fixed resolution for OCR comparison."""
    with pdf.PdfDocument(content) as doc:
        page = doc[n - 1]
        image = page.render(scale=dpi / 72).to_pil().convert("RGB")
        page.close()
        return image


def normalize_line(text):
    """Normalize line text before measuring transcription errors."""
    return " ".join(text.lower().split())


def snippet_errors(reference, observed):
    # Minimum Levenshtein distance to a substring. Ignore text outside the snippet.
    """Compare the observed excerpt with its reference transcription."""
    prev = [0] * (len(observed) + 1)
    for i, ch in enumerate(reference, 1):
        cur = [i]
        for j, c in enumerate(observed, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ch != c)))
        prev = cur
    return min(prev)

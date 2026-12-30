"""Short-lived PDF worker. Receive bytes on stdin and return a bounded result."""

import io
import json
from pathlib import Path
import sys

MAX_BYTES = 30 * 1024 * 1024


def dispatch(raw, operation, page):
    """Validate the requested page before allocating a bitmap."""
    import pypdfium2 as pdf
    from credit_review.intake.extract import analyze, scan_text

    if operation in ("read", "agreement"):
        return analyze(raw, agreement=operation == "agreement")
    with pdf.PdfDocument(raw) as doc:
        if not 1 <= page <= len(doc) <= 350:
            raise ValueError("Invalid page")
        w, h = doc.get_page_size(page - 1)
        if not (36 <= min(w, h) and max(w, h) <= 1800 and w * h <= 2600000):
            raise ValueError("Unsupported page size")
        if operation == "preview":
            bitmap = doc[page - 1].render(scale=min(2, 1550 / max(w, h)))
            buf = io.BytesIO()
            bitmap.to_pil().save(buf, format="PNG")
            bitmap.close()
            return buf.getvalue()
    if operation == "ocr":
        return dict(text=scan_text(raw, page))
    raise ValueError("Unknown operation")


def main():
    """Limit parsing time and keep exceptions and document text off the server log."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    if sys.platform != "win32":
        import resource

        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (35, 36))
        if sys.platform == "linux":
            resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    if not raw.startswith(b"%PDF-") or len(raw) > MAX_BYTES:
        raise ValueError("Invalid file")
    value = dispatch(raw, sys.argv[1], int(sys.argv[2]))
    sys.stdout.buffer.write(value if isinstance(value, bytes) else json.dumps(value).encode())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(2)

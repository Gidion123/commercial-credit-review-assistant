"""Fetch pinned Table Transformer weights and the existing fast OCR models."""

import json
from pathlib import Path
from setup_search import get, pins


def main():
    """Install the local assets required for document structure detection."""
    model = json.loads(Path("data/advanced/model.json").read_text())
    for name, files, base in [
        (
            "structure",
            model["files"],
            f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/",
        ),
        (
            "ocr",
            {f"{lang}.traineddata": pins[f"ocr/{lang}.traineddata"] for lang in ("ind", "eng")},
            "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/",
        ),
    ]:
        target = Path(".local-models", name)
        target.mkdir(exist_ok=True, parents=True)
        for file, digest in files.items():
            pins[name + "/" + file] = digest
            get((target, base, file))
    print("Table Transformer and OCR assets verified.")


if __name__ == "__main__":
    main()

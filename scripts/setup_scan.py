"""Restore the precise recognizer and dictionary used for the scan benchmark."""

import json
import hashlib
from pathlib import Path
import yaml
from setup_search import get, pins


def main():
    """Prepare local OCR assets for the scan study."""
    model = json.loads(Path("data/scan/paddle.json").read_text())
    base = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/"
    folder = Path(".local-models/paddle")
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("inference.onnx", "inference.yml"):
        pins["paddle/" + name] = model["files"][name]
        get((folder, base, name))
    chars = yaml.safe_load((folder / "inference.yml").read_text())["PostProcess"]["character_dict"]
    content = json.dumps([""] + chars + [" "]).encode()
    if hashlib.sha256(content).hexdigest() != model["files"]["vocab.json"]:
        raise ValueError("Unexpected recognition vocabulary")
    path = folder / "vocab.json"
    if path.exists() and path.read_bytes() != content:
        raise ValueError("Unexpected local vocabulary")
    if not path.exists():
        path.write_bytes(content)
    ocr = folder.parent / "ocr"
    ocr.mkdir(exist_ok=True)
    get(
        (
            ocr,
            "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/",
            "eng.traineddata",
        )
    )
    print("PaddleOCR and Tesseract assets verified.")


if __name__ == "__main__":
    main()

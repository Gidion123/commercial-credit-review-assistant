"""Recognizers for preselected financial cells. No detection or page search."""

import hashlib
import json
import math
import time
import numpy as np
from PIL import Image


def verify(root):
    """Check that the pinned OCR assets are available."""
    base = root / ".local-models"
    file = "ocr/eng.traineddata"
    pins = json.loads((root / "data/scan/paddle.json").read_text())["files"]
    files = {"paddle/" + k: v for k, v in pins.items()}
    files[file] = json.loads((root / "data/hybrid/assets.json").read_text())[file]
    for f, digest in files.items():
        if hashlib.sha256((base / f).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected OCR asset")
    return base


class Paddle:
    """Keep the Paddle recognizer and its local resources together."""

    def __init__(self, base):
        """Initialize the local recognition runtime."""
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 3
        opts.log_severity_level = 3
        self.session = ort.InferenceSession(
            str(base / "paddle/inference.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        self.vocab = json.loads((base / "paddle/vocab.json").read_text())
        self.key = self.session.get_inputs()[0].name

    def __call__(self, cell):
        """Read one crop with the configured Paddle recognizer."""
        width = math.ceil(cell.width * 48 / cell.height)
        x = np.zeros((1, 3, 48, max(width, 320)), dtype=np.float32)
        im = cell.convert("RGB").resize((width, 48), Image.Resampling.BILINEAR)
        x[0, :, :, :width] = (
            np.asarray(im, dtype=np.float32)[:, :, ::-1].transpose(2, 0, 1) / 127.5 - 1
        )
        scores = self.session.run(None, {self.key: x})[0][0]
        if scores.shape[1] != len(self.vocab):
            raise ValueError("Invalid dictionary")
        seq = scores.argmax(axis=1)
        return "".join(
            self.vocab[idx] for i, idx in enumerate(seq) if idx and (i == 0 or idx != seq[i - 1])
        )


def recognize(root, items, transform, modes):
    """Read the same crops under the requested preprocessing modes."""
    from tesserocr import PyTessBaseAPI, PSM

    base = verify(root)
    paddle = Paddle(base)
    with PyTessBaseAPI(path=str(base / "ocr"), lang="eng", psm=PSM.SINGLE_LINE) as api:
        api.SetVariable("tessedit_char_whitelist", "0123456789.,()-")
        api.SetVariable("classify_enable_learning", "0")

        def tess(cell):
            """Run Tesseract for the same crop comparison."""
            api.SetImage(cell)
            text = api.GetUTF8Text().strip()
            api.ClearAdaptiveClassifier()
            return text

        for key, cells in items:
            for name, reader in [("PaddleOCR", paddle), ("Tesseract", tess)]:
                for mode in modes[name]:
                    t = time.perf_counter()
                    raw = "|".join(reader(transform(c, mode)) for c in cells)
                    yield dict(
                        id=key,
                        reader=name,
                        mode=mode,
                        raw=raw,
                        ms=round(1000 * (time.perf_counter() - t), 2),
                    )

"""Isolated offline Table Transformer runner. Input pages are one-based."""

import json
import sys
import time
import hashlib
import resource
from pathlib import Path
import torch
from transformers import TableTransformerForObjectDetection, DetrImageProcessor
from credit_review.hybrid.ocr import bitmap


def locate(root, code, pages):
    """Locate table structure on the requested issuer pages."""
    torch.set_num_threads(5)
    start = time.perf_counter()
    folder = root / ".local-models/structure"
    spec = json.loads((root / "data/advanced/model.json").read_text())
    for name, h in spec["files"].items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != h:
            raise ValueError("Unverified model")
    manifest = json.loads((root / "data/advanced/sources.json").read_text())
    manifest.update(json.loads((root / "data/advanced/extra.json").read_text()))
    raw = (root / ".local-pdfs/advanced" / (code + ".pdf")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest[code]["sha256"]:
        raise ValueError("Unverified PDF")
    model = TableTransformerForObjectDetection.from_pretrained(folder, local_files_only=True).eval()
    processor = DetrImageProcessor.from_pretrained(folder, local_files_only=True)
    result = {"init_ms": round((time.perf_counter() - start) * 1000), "pages": {}}
    for n in pages:
        begin = time.perf_counter()
        image = bitmap(raw, n, 145)
        inputs = processor(
            images=image, size={"shortest_edge": 800, "longest_edge": 1000}, return_tensors="pt"
        )
        with torch.inference_mode():
            output = model(**inputs)
        pred = processor.post_process_object_detection(
            output, threshold=0.35, target_sizes=[(1000, 1000)]
        )[0]
        boxes = [
            dict(
                kind=model.config.id2label[int(k)],
                score=round(float(s), 4),
                bounds=[max(0, min(1000, round(float(x)))) for x in b],
            )
            for k, s, b in zip(pred["labels"], pred["scores"], pred["boxes"])
        ]
        result["pages"][str(n)] = {
            "regions": boxes,
            "ms": round((time.perf_counter() - begin) * 1000),
        }
    result["peak_mib"] = round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1048576 if sys.platform == "darwin" else 1024)
    )
    return result


if __name__ == "__main__":
    print(json.dumps(locate(Path.cwd(), sys.argv[1], list(map(int, sys.argv[2:])))))

"""Download immutable snapshots for the optional hybrid search experiment."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess

MODELS = {
    "rerank": (
        "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        "1427fd652930e4ba29e8149678df786c240d8825",
        ["sentencepiece.bpe.model"],
    ),
    "smol": (
        "HuggingFaceTB/SmolLM2-360M-Instruct",
        "a10cc1512eabd3dde888204e902eca88bddb4951",
        ["merges.txt", "vocab.json", "generation_config.json"],
    ),
}
pins = json.loads(Path("data/hybrid/assets.json").read_text())


def verify(path, key):
    """Check a local model artifact against the pinned manifest."""
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != pins[key]:
            raise ValueError(f"Different model revision for {key}")


def get(item):
    """Fetch a missing artifact and validate it before use."""
    target, base, filename = item
    path = target / filename
    key = target.name + "/" + filename
    if path.is_file():
        return verify(path, key)
    tmp = path.with_suffix(".partial." + path.suffix.lstrip("."))
    subprocess.run(
        [
            "curl",
            "--disable",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--retry",
            "2",
            "-fsSL",
            "--max-time",
            "600",
            base + filename,
            "-o",
            str(tmp),
        ],
        check=True,
    )
    if filename.endswith(".json"):
        json.loads(tmp.read_text())
    print(target, filename, tmp.stat().st_size, flush=True)
    verify(tmp, key)
    tmp.replace(path)


if __name__ == "__main__":
    jobs = []
    for alias, (repo, revision, more) in MODELS.items():
        target = Path(".local-models") / alias
        target.mkdir(parents=True, exist_ok=True)
        for filename in [
            "model.safetensors",
            "config.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
        ] + more:
            jobs.append((target, f"https://huggingface.co/{repo}/resolve/{revision}/", filename))
    target = Path(".local-models/ocr")
    target.mkdir(parents=True, exist_ok=True)
    for lang in ("eng", "ind"):
        jobs.append(
            (
                target,
                "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/",
                lang + ".traineddata",
            )
        )
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get, jobs))

    print("Reranker, comparison reader and OCR assets verified.")

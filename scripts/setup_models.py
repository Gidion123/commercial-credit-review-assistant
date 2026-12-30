"""Prepare or verify the pinned model files used by the local credit review app."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("qwen", "search", "documents")


def manifest(name):
    """Read a versioned asset list from the repository, independent of the launch directory."""
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def verify_file(path, expected):
    """Hash model files in chunks so verification never loads a full model into RAM."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing asset: {path}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}. Inspect the file before replacing it.")


def hub_snapshot(spec, check):
    """Reuse verified files from the Hugging Face cache and fetch only missing files."""
    from huggingface_hub import hf_hub_download, try_to_load_from_cache

    for filename, digest in spec["files"].items():
        args = dict(repo_id=spec["repo"], revision=spec["revision"], filename=filename)
        cached = try_to_load_from_cache(**args)
        if not isinstance(cached, str):
            if check:
                raise FileNotFoundError(f"Missing cached file: {spec['repo']}/{filename}")
            print(f"Downloading {spec['repo']}/{filename}", flush=True)
            cached = hf_hub_download(**args)
        verify_file(Path(cached), digest)


def project_files(group):
    """List the expected project-local files for search or document processing."""
    assets = manifest("hybrid/assets.json")
    if group == "documents":
        assets = {name: value for name, value in assets.items() if name.startswith("ocr/")}
        for folder, source in (
            ("structure", "advanced/model.json"),
            ("paddle", "scan/paddle.json"),
        ):
            for name, digest in manifest(source)["files"].items():
                assets[f"{folder}/{name}"] = digest
    return assets


def prepare(group, check):
    """Keep model setup separate from inference and from public filing downloads."""
    print(f"Checking {group} assets...", flush=True)
    if group in ("qwen", "search"):
        hub_snapshot(manifest("models.json")[group], check)
    if group == "qwen":
        return
    if not check:
        scripts = ("search",) if group == "search" else ("structure", "scan")
        for name in scripts:
            subprocess.run(
                [sys.executable, str(ROOT / "scripts" / f"setup_{name}.py")],
                cwd=ROOT,
                check=True,
            )
    for name, digest in project_files(group).items():
        verify_file(ROOT / ".local-models" / name, digest)


def main():
    """Set up all groups by default or inspect one group without network access."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=GROUPS, help="Limit setup to one group.")
    parser.add_argument(
        "--check", action="store_true", help="Verify local files without downloading."
    )
    args = parser.parse_args()
    if args.check:
        os.environ["HF_HUB_OFFLINE"] = "1"
    for group in [args.only] if args.only else GROUPS:
        try:
            prepare(group, args.check)
        except (
            OSError,
            ImportError,
            ValueError,
            subprocess.CalledProcessError,
            RuntimeError,
        ) as exc:
            print(f"Setup failed for {group}: {exc}", file=sys.stderr)
            return 1
        print(f"{group} verified", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

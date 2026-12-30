"""Validate exact source revisions without rewriting historical evaluation records."""

import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = json.loads((ROOT / "lab/source_versions.json").read_text())


def matches_record(path, digest):
    """Check the original file or its separately pinned, documented revision.

    Both hashes and the repository path must match the recorded pair. Even an
    additional comment requires review. Data and model outputs have no aliases.
    """
    path = Path(path).resolve()
    current = sha256(path.read_bytes()).hexdigest()
    if current == digest:
        return True
    if path.suffix != ".py" or not path.is_relative_to(ROOT):
        return False
    return VERSIONS.get(path.relative_to(ROOT).as_posix()) == {
        "measured": digest,
        "documented": current,
    }

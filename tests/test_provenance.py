"""Pin documented sources as strictly as the original benchmark inputs."""

import json
from hashlib import sha256

from lab import provenance


def test_exact_revisions_only(tmp_path, monkeypatch):
    source = tmp_path / "reader.py"
    original = b"def read(x):\n    return x\n"
    documented = original.replace(b"    return", b'    """Return the input."""\n    return')
    locked = sha256(original).hexdigest()
    pair = {"measured": locked, "documented": sha256(documented).hexdigest()}
    monkeypatch.setattr(provenance, "ROOT", tmp_path)
    monkeypatch.setattr(provenance, "VERSIONS", {"reader.py": pair, "report.json": pair})
    for content in [original, documented]:
        source.write_bytes(content)
        assert provenance.matches_record(source, locked)
    assert not provenance.matches_record(source, "other")
    for content in [documented + b"# changed\n", documented.replace(b"return x", b"return -x")]:
        source.write_bytes(content)
        assert not provenance.matches_record(source, locked)
    for name in ("report.json", "copy.py"):
        other = tmp_path / name
        other.write_bytes(documented)
        assert not provenance.matches_record(other, locked)


def test_all_documented_sources_and_recorded_worker():
    root = provenance.ROOT
    for path, pair in provenance.VERSIONS.items():
        assert sha256((root / path).read_bytes()).hexdigest() == pair["documented"]
    lock = json.loads((root / "reports/fresh-Auto-extended.json").read_text())["lock"]
    for name, digest in lock.items():
        if name.endswith(".py"):
            (path,) = (p for base in ("lab", "src") for p in (root / base).rglob(name))
            assert provenance.matches_record(path, digest)

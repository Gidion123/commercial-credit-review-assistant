"""Exercise setup and worker selection without downloading a model in CI."""

import ast
import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from credit_review.inference import interpreter
from scripts import setup_models as setup


def test_worker_uses_active_python(monkeypatch):
    monkeypatch.setenv("MODEL_PYTHON", "/no/other/project")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    assert interpreter() == Path(sys.executable)


def test_rules_only_install(monkeypatch):
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    assert interpreter() is None


def test_hub_revisions_match_serving_code():
    sources = {
        "qwen": ("lab/model.py", "NAME"),
        "search": ("src/credit_review/hybrid/encoder.py", "EMBED"),
    }
    for group, (source, key) in sources.items():
        tree = ast.parse((setup.ROOT / source).read_text())
        values = {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in (key, "REV")
        }
        spec = setup.manifest("models.json")[group]
        assert (values[key], values["REV"]) == (spec["repo"], spec["revision"])
        assert {"config.json", "model.safetensors", "tokenizer.json"} <= spec["files"].keys()


def test_check_never_downloads_missing_weights(monkeypatch):
    download = Mock()
    hub = SimpleNamespace(try_to_load_from_cache=lambda **kwargs: None, hf_hub_download=download)
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    with pytest.raises(FileNotFoundError, match="Missing cached file"):
        setup.prepare("qwen", check=True)
    download.assert_not_called()


def test_download_then_reuse_and_reject_corrupt_asset(tmp_path, monkeypatch):
    path = tmp_path / "weight.bin"
    path.write_bytes(b"verified")
    spec = dict(
        repo="demo", revision="rev", files={path.name: hashlib.sha256(b"verified").hexdigest()}
    )
    download = Mock(return_value=str(path))
    cached = Mock(side_effect=[None, str(path), str(path)])
    monkeypatch.setitem(
        sys.modules,
        "huggingface_hub",
        SimpleNamespace(
            try_to_load_from_cache=cached,
            hf_hub_download=download,
        ),
    )
    setup.hub_snapshot(spec, check=False)
    setup.hub_snapshot(spec, check=True)
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        setup.hub_snapshot(spec, check=False)
    download.assert_called_once_with(repo_id="demo", revision="rev", filename=path.name)


def test_document_check_is_read_only(tmp_path, monkeypatch):
    files = setup.project_files("documents")
    assert {
        "paddle/vocab.json",
        "ocr/ind.traineddata",
        "structure/model.safetensors",
    } <= files.keys()
    monkeypatch.setattr(setup, "ROOT", tmp_path)
    monkeypatch.setattr(setup, "project_files", lambda group: files)
    run = Mock()
    monkeypatch.setattr(setup.subprocess, "run", run)
    with pytest.raises(FileNotFoundError):
        setup.prepare("documents", check=True)
    run.assert_not_called()
    assert not list(tmp_path.iterdir())

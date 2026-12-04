from __future__ import annotations

LAYER = "static"

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import zenodo_sandbox_dryrun as zs  # noqa: E402


def _workspace(tmp_path):
    zenodo = tmp_path / "zenodo"
    zenodo.mkdir()
    payload = {"upload_type": "publication", "publication_type": "preprint",
               "access_right": "open", "license": "CC-BY-4.0",
               "title": "T", "creators": [{"name": "A"}],
               "description": "desc"}
    (zenodo / "a.json").write_text(json.dumps(payload), encoding="utf-8")
    (zenodo / "bad.json").write_text(json.dumps({"title": "x"}), encoding="utf-8")
    return zenodo


def test_validate_payload_flags_missing_fields():
    problems = zs.validate_payload({"title": "x"})
    assert any("upload_type" in p for p in problems)


def test_validate_payload_accepts_a_complete_payload():
    payload = {"upload_type": "publication", "publication_type": "preprint",
               "access_right": "open", "license": "CC-BY-4.0",
               "title": "T", "creators": [{"name": "A"}],
               "description": "desc"}
    assert zs.validate_payload(payload) == []


def test_run_validates_without_network(tmp_path):
    zenodo = _workspace(tmp_path)
    results = zs.run(directory=zenodo, token=None, validate_only=True)
    assert len(results) == 2
    assert any(r.get("status") == "validated" for r in results)
    assert any(r.get("problems") for r in results)


def test_run_creates_and_deletes_a_draft_with_a_token(tmp_path, monkeypatch):
    zenodo = _workspace(tmp_path)
    # keep only the good payload
    (zenodo / "bad.json").unlink()

    calls = {"create": 0, "delete": 0}

    def fake_create(payload, token):
        calls["create"] += 1
        return 201, {"id": 42}

    def fake_delete(dep_id, token):
        calls["delete"] += 1
        assert dep_id == 42
        return 204, {}

    monkeypatch.setattr(zs, "create_draft", fake_create)
    monkeypatch.setattr(zs, "delete_draft", fake_delete)

    results = zs.run(directory=zenodo, token="tok", validate_only=False)
    assert results[0]["status"].startswith("ok")
    assert calls["create"] == 1
    assert calls["delete"] == 1


def test_run_reports_a_failed_create(tmp_path, monkeypatch):
    zenodo = _workspace(tmp_path)
    (zenodo / "bad.json").unlink()

    monkeypatch.setattr(zs, "create_draft", lambda payload, token: (400, {"message": "no"}))
    monkeypatch.setattr(zs, "delete_draft", lambda dep_id, token: (204, {}))

    results = zs.run(directory=zenodo, token="tok", validate_only=False)
    assert results[0]["status"] == "create failed"
    assert "create_status" in results[0]


def test_main_returns_2_when_blocked(tmp_path, monkeypatch, capsys):
    zenodo = _workspace(tmp_path)
    (zenodo / "bad.json").unlink()
    monkeypatch.setattr("sys.argv", ["x", "--directory", str(zenodo)])
    # no token in env
    monkeypatch.delenv("ZENODO_SANDBOX_TOKEN", raising=False)
    rc = zs.main()
    assert rc == 2

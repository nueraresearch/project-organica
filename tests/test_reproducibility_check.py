from __future__ import annotations

LAYER = "static"

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import reproducibility_check as rc  # noqa: E402


def test_the_expected_hash_file_names_all_three_papers():
    expected = rc.load_expected()
    assert len(expected["papers"]) == 3
    paths = [e["path"] for e in expected["papers"]]
    assert any("01_developmental" in p for p in paths)
    assert any("02_persistent" in p for p in paths)
    assert any("07_architecture" in p for p in paths)
    for entry in expected["papers"]:
        assert len(entry["sha256"]) == 64


def test_check_pdfs_passes_on_matching_bytes(tmp_path, monkeypatch):
    data = b"hello"
    digest = hashlib.sha256(data).hexdigest()
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(data)
    expected = {"papers": [{"paper": "p", "path": str(pdf.relative_to(REPO))
                           if False else str(pdf), "sha256": digest,
                           "bytes": len(data)}]}
    # path must be repo-relative for rc.check_pdfs (it joins REPO)
    rel = pdf.relative_to(REPO) if pdf.is_relative_to(REPO) else None
    if rel is None:
        # fall back: put the file under the repo
        target = REPO / "papers" / "build" / "_tmp_test.pdf"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        expected = {"papers": [{"paper": "p", "path": str(target.relative_to(REPO)),
                               "sha256": digest, "bytes": len(data)}]}
        assert rc.check_pdfs(expected) == []
        target.unlink()
    else:
        assert rc.check_pdfs(expected) == []


def test_check_pdfs_reports_a_hash_mismatch(tmp_path):
    target = REPO / "papers" / "build" / "_tmp_mismatch.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"hello")
    expected = {"papers": [{"paper": "p", "path": str(target.relative_to(REPO)),
                           "sha256": "0" * 64, "bytes": 5}]}
    problems = rc.check_pdfs(expected)
    assert any("hash differs" in p for p in problems)
    target.unlink()


def test_check_pdfs_reports_a_missing_file():
    expected = {"papers": [{"paper": "p",
                           "path": "papers/build/does-not-exist.pdf",
                           "sha256": "0" * 64, "bytes": 5}]}
    problems = rc.check_pdfs(expected)
    assert any("missing" in p.lower() for p in problems)


def test_clean_outputs_removes_build_artifacts(tmp_path):
    build = tmp_path / "build"
    build.mkdir()
    stray = build / "_stray.pdf"
    stray.write_bytes(b"x")
    removed = rc.clean_outputs(build_dir=build)
    assert not stray.exists()
    assert any("_stray.pdf" in r for r in removed)

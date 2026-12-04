from __future__ import annotations

LAYER = "static"

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import zenodo_resolve as zr  # noqa: E402


def test_record_id_from_doi_extracts_the_trailing_number():
    assert zr.record_id_from_doi("10.5281/zenodo.24815247") == "24815247"


def test_offline_check_passes_on_the_committed_tree():
    problems = zr.check(offline=True)
    assert problems == [], problems


def test_offline_check_flags_a_paper_missing_the_software_doi(tmp_path, monkeypatch):
    # point METADATA_DIR at a copy where one paper drops the software DOI
    meta = tmp_path / "zenodo"
    meta.mkdir()
    import shutil
    for src in (REPO / "zenodo").glob("*.json"):
        data = json.loads(src.read_text(encoding="utf-8"))
        if src.name.startswith("paper-"):
            data["related_identifiers"] = []
        (meta / src.name).write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(zr, "METADATA_DIR", meta)
    monkeypatch.setattr(zr, "CITATION", REPO / "CITATION.cff")
    problems = zr.check(offline=True)
    assert any("does not name the software DOI" in p for p in problems)


def test_remote_check_compares_title_creators_licence(monkeypatch):
    local = zr._local_software_payload()
    remote = {"metadata": {"title": local["title"],
                           "creators": local["creators"],
                           "license": local["license"]}}
    monkeypatch.setattr(zr, "fetch_record", lambda doi, fetcher=None: remote)
    problems = zr.check(offline=False)
    assert problems == [], problems


def test_remote_check_reports_a_title_mismatch(monkeypatch):
    local = zr._local_software_payload()
    remote = {"metadata": {"title": "DIFFERENT",
                           "creators": local["creators"],
                           "license": local["license"]}}
    monkeypatch.setattr(zr, "fetch_record", lambda doi, fetcher=None: remote)
    problems = zr.check(offline=False)
    assert any("title differs" in p for p in problems)


def test_remote_check_reports_a_network_failure(monkeypatch):
    def boom(doi, fetcher=None):
        raise RuntimeError("no network")
    monkeypatch.setattr(zr, "fetch_record", boom)
    problems = zr.check(offline=False)
    assert any("could not fetch" in p for p in problems)

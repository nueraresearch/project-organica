"""Tests for ``benchmarks/propagate_dois.py``.

All tests operate on temporary copies of the four target files so the real
documentation is never touched.  Network access is avoided by monkeypatching
``compute_dois``.
"""

from __future__ import annotations

LAYER = "static"  # benchmarks/test_layers.py: temp-dir copies only; runs no engine

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import propagate_dois as pd  # noqa: E402

FAKE_DOIS = {
    "01": ("10.5281/zenodo.9990001", "10.5281/zenodo.9990000", "v1.0.9"),
    "02": ("10.5281/zenodo.9990003", "10.5281/zenodo.9990002", "v1.0.9"),
    "07": ("10.5281/zenodo.9990005", "10.5281/zenodo.9990004", "v1.0.9"),
}

PAPER_MARKER = "<!-- zenodo:revision-log -->"


def _setup(tmp_path, citation_has_dois=False, manual_has_marker=True):
    """Create a fake REPO layout with the four target files."""
    (tmp_path / "papers").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "zenodo").mkdir()

    # papers/README.md
    (tmp_path / "papers" / "README.md").write_text(
        "# Papers\n\nSoftware record: 10.5281/zenodo.24815247\n",
        encoding="utf-8",
    )
    # CITATION.cff
    if citation_has_dois:
        citation = (
            "cff-version: 1.2.0\n"
            "keywords:\n"
            "  - x\n"
            "identifiers:\n"
            "  - type: doi\n"
            "    value: \"10.5281/zenodo.9990001\"\n"
            "  - type: doi\n"
            "    value: \"10.5281/zenodo.9990003\"\n"
            "  - type: doi\n"
            "    value: \"10.5281/zenodo.9990005\"\n"
        )
    else:
        citation = (
            "cff-version: 1.2.0\n"
            "keywords:\n"
            "  - x\n"
        )
    (tmp_path / "CITATION.cff").write_text(citation, encoding="utf-8")
    # CHANGELOG.md
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n### Added\n\n- initial\n", encoding="utf-8")
    # docs/USER-MANUAL.md
    manual = "# Manual\n\n| 2026-01-01 | initial |\n"
    if manual_has_marker:
        manual += "\n" + PAPER_MARKER + "\n"
    (tmp_path / "docs" / "USER-MANUAL.md").write_text(manual, encoding="utf-8")
    return tmp_path


def _run(monkeypatch, tmp_path, args):
    monkeypatch.setattr(pd, "REPO", tmp_path)
    monkeypatch.setattr(pd, "compute_dois", lambda token: dict(FAKE_DOIS))
    return pd.main(["--environment", "production"] + args)


def test_check_exits_0_when_in_sync(monkeypatch, tmp_path):
    _setup(tmp_path, citation_has_dois=True)
    rc = _run(monkeypatch, tmp_path, ["--check"])
    assert rc == 0


def test_check_exits_1_when_out_of_sync(monkeypatch, tmp_path):
    _setup(tmp_path, citation_has_dois=False)
    rc = _run(monkeypatch, tmp_path, ["--check"])
    assert rc == 1


def test_idempotency_second_run_no_changes(monkeypatch, tmp_path):
    _setup(tmp_path, citation_has_dois=False)
    # First run applies changes.
    rc1 = _run(monkeypatch, tmp_path, ["--apply"])
    assert rc1 == 0
    # Second run should report no changes.
    rc2 = _run(monkeypatch, tmp_path, ["--check"])
    assert rc2 == 0


def test_add_version_appends_to_all_files(monkeypatch, tmp_path):
    _setup(tmp_path, citation_has_dois=True)
    rc = _run(monkeypatch, tmp_path,
              ["--add-version", "v1.0.2", "--description", "test corr", "--apply"])
    assert rc == 0
    readme = (tmp_path / "papers" / "README.md").read_text()
    citation = (tmp_path / "CITATION.cff").read_text()
    changelog = (tmp_path / "CHANGELOG.md").read_text()
    manual = (tmp_path / "docs" / "USER-MANUAL.md").read_text()
    assert "Revised v1.0.2" in readme
    assert "Revised preprints (v1.0.2)" in changelog
    assert "Revised preprints (v1.0.2)" in manual
    assert "9990001" in citation  # already present from seed
    # second append with same label is a no-op
    rc2 = _run(monkeypatch, tmp_path,
                ["--add-version", "v1.0.2", "--description", "test corr", "--check"])
    # --check should now be clean for the add-version-triggered edits? The
    # citation still has the (already-present) DOIs; changelog/manual/readme
    # gained entries on first run, so second run reports no changes.
    assert rc2 == 0


def test_add_version_duplicate_guard(monkeypatch, tmp_path):
    _setup(tmp_path, citation_has_dois=True)
    _run(monkeypatch, tmp_path,
         ["--add-version", "v1.0.2", "--description", "test corr", "--apply"])
    # count occurrences before
    manual_before = (tmp_path / "docs" / "USER-MANUAL.md").read_text()
    n_before = manual_before.count("Revised preprints (v1.0.2)")
    _run(monkeypatch, tmp_path,
         ["--add-version", "v1.0.2", "--description", "test corr", "--apply"])
    manual_after = (tmp_path / "docs" / "USER-MANUAL.md").read_text()
    n_after = manual_after.count("Revised preprints (v1.0.2)")
    assert n_before == n_after == 1

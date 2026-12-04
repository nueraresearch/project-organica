"""Guards for the pinned paper toolchain and the one-command build.

The defect these tests exist for: the papers could only be rebuilt on the
machine that had pandoc and MiKTeX installed by hand, in a scratch directory a
workspace restore deletes.  Each test below is a property that has to hold for
the replacement to be worth anything -- the pins name what they download, a
pin that does not match is refused rather than unpacked, the binaries are found
without being on PATH, and the one command runs its steps in the only order
that works.
"""

from __future__ import annotations

LAYER = "static"  # reads the deposit manifest and writes temp files; runs no engine
import io
import json
import os
import re
import tarfile
from pathlib import Path

import pytest

from benchmarks import paper_build, paper_toolchain


def test_every_pin_names_its_version_and_carries_a_checksum():
    for pin in paper_toolchain.PINS:
        assert pin["url"].startswith("https://"), pin["name"]
        assert pin["version"] in pin["url"], (
            "%s: the URL does not carry the pinned version %r, so a version "
            "bump can leave a stale download behind"
            % (pin["name"], pin["version"]))
        assert re.fullmatch(r"[0-9a-f]{64}", pin["sha256"]), pin["name"]
    assert len({pin["sha256"] for pin in paper_toolchain.PINS}) == len(
        paper_toolchain.PINS), "two pins share a checksum"


def test_an_empty_prefix_names_both_missing_tools(tmp_path):
    problems = "\n".join(paper_toolchain.missing(tmp_path))
    assert "pandoc" in problems
    assert "pdfLaTeX" in problems


def test_a_download_that_does_not_match_its_pin_is_deleted(tmp_path):
    class Response(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.close()
            return False

    dest = tmp_path / "archive"
    with pytest.raises(SystemExit) as caught:
        paper_toolchain._download("https://example.invalid/x", dest, "0" * 64,
                                  fetcher=lambda url: Response(b"wrong bytes"))
    assert "did not match" in str(caught.value)
    assert not dest.exists(), "a rejected archive was left on disk"


def test_extraction_strips_the_single_top_level_directory(tmp_path):
    staging = tmp_path / "src" / "pandoc-3.14" / "bin"
    staging.mkdir(parents=True)
    (staging / "pandoc").write_text("#!/bin/sh\n", encoding="utf-8")
    archive = tmp_path / "pandoc.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(staging.parent, arcname="pandoc-3.14")

    dest = tmp_path / "out"
    paper_toolchain._extract_stripped(archive, dest)

    assert (dest / "bin" / "pandoc").is_file()
    assert not (dest / "pandoc-3.14").exists()


def _fake_prefix(tmp_path: Path) -> Path:
    root = tmp_path / "tools"
    (root / "pandoc" / "bin").mkdir(parents=True)
    pandoc = root / "pandoc" / "bin" / "pandoc"
    pandoc.write_text("#!/bin/sh\n", encoding="utf-8")
    pandoc.chmod(0o755)
    tex = root / paper_toolchain.TEX_BIN
    tex.mkdir(parents=True)
    (tex / "pdflatex").write_text("#!/bin/sh\n", encoding="utf-8")
    return root


def test_find_tools_prefers_the_pinned_prefix_over_path(monkeypatch, tmp_path):
    root = _fake_prefix(tmp_path)
    monkeypatch.setenv("PATH", "")
    pandoc, latex = paper_toolchain.find_tools(root)
    assert Path(pandoc) == paper_toolchain.pandoc_bin(root)
    assert Path(latex) == paper_toolchain.latex_bin(root)


def test_activate_puts_the_toolchain_first_on_path(monkeypatch, tmp_path):
    root = _fake_prefix(tmp_path)
    monkeypatch.setenv("PATH", "/usr/bin")
    env = paper_toolchain.activate(root)
    first, second = env["PATH"].split(os.pathsep)[:2]
    assert first == str(paper_toolchain.tex_bin_dir(root))
    assert second == str(paper_toolchain.pandoc_bin(root).parent)
    assert os.environ["PATH"] == env["PATH"]


def test_the_one_command_runs_its_steps_in_the_only_working_order(
        monkeypatch, tmp_path):
    """Toolchain, then render, then manifest -- the bundles copy the PDFs."""
    calls: list[str] = []

    monkeypatch.setattr(
        paper_build.paper_toolchain, "ensure",
        lambda root=None, fetcher=None: (calls.append("ensure"),
                                         ("/pandoc", "/pdflatex"))[1])
    monkeypatch.setattr(
        paper_build.paper_toolchain, "activate",
        lambda root=None: (calls.append("activate"), {})[1])
    monkeypatch.setattr(
        paper_build.render_papers, "render",
        lambda rel, pandoc, latex: (calls.append(
            "render:" + Path(rel).name), tmp_path / "x.pdf")[1])
    monkeypatch.setattr(
        paper_build.deposit_bundle, "build_software",
        lambda ref: (calls.append("software"), [])[1])
    monkeypatch.setattr(
        paper_build.deposit_bundle, "build_paper",
        lambda key: (calls.append("paper:" + key), [])[1])
    monkeypatch.setattr(
        paper_build.deposit_bundle, "build_reproduction",
        lambda: (calls.append("reproduction"), [])[1])
    manifest = {
        "records": {name: {"files": []} for name in
                    ("software", "paper-01", "paper-02", "paper-07",
                     "reproduction")},
        "cited_artifact_missing": [],
    }
    monkeypatch.setattr(
        paper_build.deposit_bundle, "write_manifests",
        lambda ref, bundles: (calls.append("manifest"), manifest)[1])
    monkeypatch.setattr(paper_build.deposit_bundle, "OUT",
                        tmp_path / "deposit")

    built = paper_build.build()

    assert calls[0] == "ensure"
    assert calls[1] == "activate"
    assert calls[2:5] == ["render:01_developmental_structure_formation.md",
                          "render:02_persistent_structural_provenance.md",
                          "render:07_architecture_predictions_reversed.md"]
    assert calls[-1] == "manifest"
    assert "software" in calls and "reproduction" in calls
    assert built is manifest


def test_check_reports_a_build_that_was_never_made(monkeypatch, tmp_path):
    monkeypatch.setattr(paper_build.paper_toolchain, "missing",
                        lambda root=None: [])
    problems = "\n".join(paper_build.problems(out=tmp_path / "deposit",
                                              pdf_dir=tmp_path / "build"))
    assert "PDF missing" in problems
    assert "manifest missing" in problems


def test_check_fails_when_a_bundled_file_no_longer_matches(monkeypatch, tmp_path):
    monkeypatch.setattr(paper_build.paper_toolchain, "missing",
                        lambda root=None: [])
    pdf_dir = tmp_path / "build"
    pdf_dir.mkdir()
    for rel in paper_build.render_papers.PAPERS:
        (pdf_dir / (Path(rel).stem + ".pdf")).write_bytes(b"%PDF-1.4\n")
    out = tmp_path / "deposit"
    (out / "paper-01").mkdir(parents=True)
    (out / "paper-01" / "paper.pdf").write_bytes(b"changed after the manifest")
    (out / "MANIFEST.json").write_text(json.dumps({
        "records": {"paper-01": {"files": [{
            "key": "paper.pdf", "checksum": "sha256:" + "0" * 64}]}},
        "cited_artifact_missing": [],
    }), encoding="utf-8")

    problems = paper_build.problems(out=out, pdf_dir=pdf_dir)
    assert any("checksum no longer matches" in line for line in problems)

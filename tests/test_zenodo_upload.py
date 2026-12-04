"""Guards for the assembled Zenodo upload set.

The set exists to be copied into a web form under time pressure, so the two
things that must hold are that every file is present and unmodified, and that
the checklist still says the order that works: the software record first, then
the two papers, with the paper DOIs added to the record's metadata afterwards.
"""

from __future__ import annotations

LAYER = "static"  # reads the deposit manifest and writes temp files; runs no engine
import json

from benchmarks import zenodo_upload

FIELDS = {
    "upload_type": "publication",
    "publication_type": "preprint",
    "access_right": "open",
    "license": "CC-BY-4.0",
    "title": "A title",
    "creators": [{"name": "Beebe, Jeremy Blain Thompson",
                  "affiliation": "Nuera RDL",
                  "orcid": "0009-0009-2394-9714"}],
    "description": "x" * 40,
    "keywords": ["one", "two"],
    "related_identifiers": [{"scheme": "url",
                             "identifier": "https://example.invalid/repo",
                             "relation": "isSupplementedBy"}],
}


def _workspace(tmp_path, monkeypatch):
    deposit = tmp_path / "deposit"
    records = {
        "paper-01": ["01.pdf", "01.md"],
        "paper-02": ["02.pdf"],
        "paper-07": ["07.pdf"],
        "software": ["software.tar.gz"],
        "reproduction": ["REPRODUCE.md", "ENVIRONMENT.json"],
    }
    manifest = {"software_version": "0.12.0", "software_commit": "deadbeef",
                "records": {}}
    for record, names in records.items():
        (deposit / record).mkdir(parents=True)
        manifest["records"][record] = {"files": [{"key": name} for name in names]}
        for name in names:
            (deposit / record / name).write_bytes(b"%s/%s" % (
                record.encode(), name.encode()))
    (deposit / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")

    metadata = tmp_path / "zenodo"
    metadata.mkdir()
    for name in ("paper-01-preprint.json", "paper-02-preprint.json",
                 "paper-07-preprint.json", "software-v0.12.0.json"):
        (metadata / name).write_text(json.dumps({"metadata": FIELDS}),
                                     encoding="utf-8")

    monkeypatch.setattr(zenodo_upload, "DEPOSIT", deposit)
    monkeypatch.setattr(zenodo_upload, "OUT", tmp_path / "upload")
    monkeypatch.setattr(zenodo_upload, "METADATA", metadata)
    return tmp_path / "upload"


def test_every_record_lands_in_its_own_numbered_directory(tmp_path, monkeypatch):
    out = _workspace(tmp_path, monkeypatch)
    payload = zenodo_upload.build()

    assert [payload["records"][record]["directory"] for record in zenodo_upload.ORDER] == [
        "01-software", "02-paper-01", "03-paper-02", "04-paper-07",
        "05-reproduction"]
    for record, info in payload["records"].items():
        for entry in info["files"]:
            path = out / entry["path"]
            assert path.is_file(), path
            assert zenodo_upload.sha256(path) == entry["sha256"]
    assert (out / "metadata" / "paper-01-preprint.json").is_file()
    assert (out / "README.md").is_file()
    assert len(payload["files"]) == 7


def test_the_checklist_puts_the_software_record_before_the_papers(tmp_path, monkeypatch):
    _workspace(tmp_path, monkeypatch)
    zenodo_upload.build()
    checklist = (tmp_path / "upload" / "README.md").read_text(encoding="utf-8")

    software = checklist.index("Step 1 — the software record")
    first = checklist.index("Step 2 — Paper 01")
    second = checklist.index("Step 3 — Paper 02")
    third = checklist.index("Step 4 — Paper 07")
    assert software < first < second < third, (
        "a release mints the software record in one action; its paper links can "
        "be added afterwards, and a record's files cannot be changed later")
    assert "isDocumentedBy" in checklist
    assert "Do not publish this as a record" in checklist
    assert "irreversible" in checklist
    assert "manual fallback" in checklist, (
        "the checklist must not present the software files as the normal upload")


def test_check_catches_a_file_that_changed_after_the_set_was_built(
        tmp_path, monkeypatch):
    out = _workspace(tmp_path, monkeypatch)
    zenodo_upload.build()
    assert zenodo_upload.check() == []

    (out / "02-paper-01" / "01.pdf").write_bytes(b"edited by hand")
    problems = zenodo_upload.check()
    assert any("checksum differs" in line for line in problems)

    (out / "02-paper-01" / "01.md").unlink()
    assert any("missing: 02-paper-01/01.md" in line
               for line in zenodo_upload.check())

"""Regression guards for the Zenodo deposition tracker.

The tracker (``zenodo/latest_depositions.json``) holds the latest *published*
deposition ID per paper and feeds ``--new-version``.  It must therefore be
updated only when a deposition was actually published.  A deleted draft
(``--delete-after``) or a failed publication must never overwrite it,
otherwise the next ``--new-version`` run points at a deleted/unpublished
deposition and fails.
"""

from __future__ import annotations

LAYER = "static"

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import zenodo_deposit as zd  # noqa: E402


def _patch(monkeypatch, initial=None, result=None):
    initial = initial if initial is not None else {"07": 1000}
    monkeypatch.setattr(zd, "load_latest_depositions", lambda: dict(initial))
    saved = {"calls": []}
    monkeypatch.setattr(zd, "save_latest_depositions",
                        lambda data: saved["calls"].append(dict(data)))
    if result is not None:
        monkeypatch.setattr(zd, "deposit_paper", lambda *a, **k: dict(result))
    monkeypatch.setenv("ZENODO_SANDBOX_TOKEN", "tok")
    return saved


def test_tracker_not_updated_for_deleted_draft(monkeypatch):
    saved = _patch(monkeypatch, result={
        "paper": "07", "name": "x",
        "status": "ok (draft created, uploaded, and deleted)",
        "draft_id": 9999, "upload_errors": [],
    })
    rc = zd.main(["--environment", "sandbox", "--papers", "07", "--delete-after"])
    assert rc == 0
    assert saved["calls"] == [], (
        "a deleted draft must not overwrite the tracker")


def test_tracker_not_updated_on_failed_publication(monkeypatch):
    saved = _patch(monkeypatch, result={
        "paper": "07", "name": "x",
        "status": "publish failed", "draft_id": 9999,
        "upload_errors": [], "publish_status": 400,
    })
    rc = zd.main(["--environment", "sandbox", "--papers", "07", "--publish"])
    assert rc == 1
    assert saved["calls"] == [], (
        "a failed publication must not overwrite the tracker")


def test_tracker_not_updated_for_unpublished_draft(monkeypatch):
    saved = _patch(monkeypatch, result={
        "paper": "07", "name": "x",
        "status": "draft created (not published)", "draft_id": 9999,
        "upload_errors": [],
    })
    rc = zd.main(["--environment", "sandbox", "--papers", "07"])
    assert rc == 0
    assert saved["calls"] == [], (
        "an unpublished draft must not overwrite the tracker")


def test_tracker_updated_after_successful_publication(monkeypatch):
    saved = _patch(monkeypatch, result={
        "paper": "07", "name": "x",
        "status": "published", "draft_id": 2000,
        "doi": "10.5281/zenodo.2000", "upload_errors": [],
    })
    rc = zd.main(["--environment", "sandbox", "--papers", "07", "--publish"])
    assert rc == 0
    assert saved["calls"], "tracker must update after a successful publication"
    assert saved["calls"][-1]["07"] == 2000
    # prior value preserved for other papers is not relevant here; ensure
    # the new id landed
    assert saved["calls"][-1]["07"] != 1000


# --- The supersession audit, and the clean checkout it has to survive -------
#
# The six paper records carry a declared v1.0.0 -> v1.0.1 pair.  `--verify`
# audits it, and the audit must decide the exit code in a clean checkout, where
# the gitignored `zenodo-upload/` bundles do not exist.  These four tests pin
# both halves: the file audit degrades to NOT CHECKED rather than failing or
# crashing, and the supersession audit still fails when a relation is dropped.


def _record(dep_id, version, related=None):
    return (200, {
        "id": dep_id,
        "doi": "10.5281/zenodo.%d" % dep_id,
        "conceptdoi": "10.5281/zenodo.%d" % (dep_id - 1),
        "state": "done",
        "metadata": {"version": version,
                     "related_identifiers": list(related or []),
                     "notes": "Source commit: abc1234"},
        "files": [],
    })


def _supersession_fetch(drop=None):
    """Serve the six supersession records; ``drop`` removes one relation."""
    def fetch(base, token, dep_id):
        for paper_id, pair in zd.SUPERSEDED.items():
            old, new = pair["superseded"], pair["canonical"]
            if dep_id == old:
                related = [{"scheme": "doi", "identifier": zd._record_doi(new),
                            "relation": "isObsoletedBy"}]
                if drop == ("isObsoletedBy", paper_id):
                    related = []
                return _record(old, "v1.0.0", related)
            if dep_id == new:
                related = [{"scheme": "doi", "identifier": zd._record_doi(old),
                            "relation": "obsoletes"}]
                if drop == ("obsoletes", paper_id):
                    related = []
                return _record(new, "v1.0.1", related)
        raise AssertionError("unexpected record %s" % dep_id)
    return fetch


def test_verify_supersession_passes_on_the_declared_pairs(monkeypatch):
    monkeypatch.setattr(zd, "fetch_deposition", _supersession_fetch())
    results = zd.verify_supersession("https://zenodo.org", "tok",
                                     ["01", "02", "07"])
    assert [r["status"] for r in results] == ["PASS", "PASS", "PASS"]


def test_verify_supersession_fails_when_a_relation_is_dropped(monkeypatch):
    monkeypatch.setattr(zd, "fetch_deposition",
                        _supersession_fetch(drop=("obsoletes", "02")))
    results = {r["paper"]: r for r in zd.verify_supersession(
        "https://zenodo.org", "tok", ["01", "02", "07"])}
    assert results["01"]["status"] == "PASS"
    assert results["02"]["status"] == "FAIL"
    assert results["02"]["checks"]["canonical_obsoletes_superseded"] is False
    assert results["02"]["checks"]["superseded_isObsoletedBy_canonical"] is True


def test_verify_paper_marks_an_absent_bundle_as_not_checked(monkeypatch, tmp_path):
    """A clean checkout has the records but not the gitignored bundles."""
    monkeypatch.setitem(zd.PAPERS["01"], "bundle", tmp_path / "absent")
    monkeypatch.setattr(zd, "fetch_deposition",
                        lambda *a: _live_paper("01"))

    def _never(*a, **k):
        raise AssertionError(
            "the remote file list must not be requested without local bundles")

    monkeypatch.setattr(zd, "list_deposition_files", _never)
    result = zd.verify_paper("https://zenodo.org", "tok", "01", 24836569)
    assert result["status"] == "PASS"
    assert result["files_checked"] is False
    assert "all_files_present" not in result["checks"]
    reason = result["files_not_checked_because"]
    assert "gitignored" in reason and "zenodo_upload" in reason, reason


def test_verify_exit_code_follows_the_supersession_audit_without_bundles(monkeypatch):
    """The guard we kept must be the thing that decides a clean checkout."""
    monkeypatch.setattr(zd, "verify_paper", lambda base, token, pid, dep: {
        "paper": pid, "status": "PASS", "checks": {},
        "files_checked": False,
        "conceptdoi": "10.5281/zenodo.24836568"})
    monkeypatch.setattr(zd, "verify_software",
                        lambda *a, **k: {"status": "PASS", "checks": {}})
    argv = ["--environment", "production", "--token", "tok", "--verify"]

    monkeypatch.setattr(zd, "fetch_deposition", _supersession_fetch())
    assert zd.main(list(argv)) == 0

    monkeypatch.setattr(zd, "fetch_deposition",
                        _supersession_fetch(drop=("isObsoletedBy", "07")))
    assert zd.main(list(argv)) == 1


def test_verify_skips_content_only_of_build_stamped_files(monkeypatch, tmp_path):
    """A rebuild cannot match ENVIRONMENT.json, REPRODUCE.md or SHA256SUMS.repro.

    They carry the build date, the platform, the Python version and the absolute
    toolchain paths, so their bytes belong to the machine and the day.  They are
    still required to be present, and every source-determined file is still
    compared: this test would fail if the exclusion swallowed a real drift.
    """
    bundle = tmp_path / "02-paper-01"
    bundle.mkdir()
    (bundle / "paper.pdf").write_bytes(b"a paper")
    (bundle / "ENVIRONMENT.json").write_bytes(b"built today")
    repro = tmp_path / "05-reproduction"
    repro.mkdir()
    (repro / "REPRODUCE.md").write_bytes(b"built today")
    (repro / "SHA256SUMS").write_bytes(b"built today")

    monkeypatch.setitem(zd.PAPERS["01"], "bundle", bundle)
    monkeypatch.setattr(zd, "REPRO_DIR", repro)
    monkeypatch.setattr(zd, "fetch_deposition",
                        lambda *a: _live_paper("01"))

    def remote(paper_md5):
        return [{"filename": "paper.pdf", "checksum": "md5:" + paper_md5},
                {"filename": "ENVIRONMENT.json", "checksum": "md5:5fe23f0f"},
                {"filename": "REPRODUCE.md", "checksum": "md5:a407ce55"},
                {"filename": "SHA256SUMS.repro", "checksum": "md5:162e8086"}]

    monkeypatch.setattr(zd, "list_deposition_files",
                        lambda *a: remote(zd.compute_md5(bundle / "paper.pdf")))
    result = zd.verify_paper("https://zenodo.org", "tok", "01", 24836569)
    assert result["files_not_compared"] == [
        "ENVIRONMENT.json", "REPRODUCE.md", "SHA256SUMS.repro"]
    assert result["checks"]["checksums_match"] is True
    assert result["mismatched_checksums"] == []

    monkeypatch.setattr(zd, "list_deposition_files",
                        lambda *a: remote("00000000000000000000000000000000"))
    result = zd.verify_paper("https://zenodo.org", "tok", "01", 24836569)
    assert result["checks"]["checksums_match"] is False
    assert [m["file"] for m in result["mismatched_checksums"]] == ["paper.pdf"]


# --- The metadata comparison: a web-interface edit must be caught -------------
#
# A published record's metadata stays editable in Zenodo's web interface.  Such
# an edit changes no file in this repository, so the file checksums cannot see
# it and a version-only check cannot either: the audit compares every field of
# `zenodo/paper-0N-preprint.json` with the live record and fails on a difference.


def _committed(paper_id):
    return json.loads((REPO / "zenodo" / ("paper-%s-preprint.json" % paper_id))
                      .read_text(encoding="utf-8"))


def _live_metadata(paper_id):
    """The live metadata as Zenodo returns it for a record we did not edit.

    It carries the committed fields minus community membership (which the API
    does not echo), the licence lower-cased, and the four fields Zenodo assigns
    itself.
    """
    live = {k: v for k, v in _committed(paper_id).items()
            if k != "communities"}
    live["license"] = live["license"].lower()
    live["doi"] = "10.5281/zenodo.24836569"
    live["prereserve_doi"] = {"doi": "10.5281/zenodo.24836569",
                              "recid": 24836569}
    live["publication_date"] = "2026-12-04"
    live["imprint_publisher"] = "Zenodo"
    return live


def _live_paper(paper_id, metadata=None):
    return (200, {
        "id": 24836569,
        "doi": "10.5281/zenodo.24836569",
        "conceptdoi": "10.5281/zenodo.24836568",
        "state": "done",
        "metadata": _live_metadata(paper_id) if metadata is None else metadata,
        "files": [],
    })


def _verify_01(monkeypatch, tmp_path, metadata=None):
    monkeypatch.setitem(zd.PAPERS["01"], "bundle", tmp_path / "absent")
    monkeypatch.setattr(zd, "fetch_deposition",
                        lambda *a: _live_paper("01", metadata))
    return zd.verify_paper("https://zenodo.org", "tok", "01", 24836569)


def test_verify_passes_when_the_live_metadata_is_the_committed_record(
        monkeypatch, tmp_path):
    result = _verify_01(monkeypatch, tmp_path)
    assert result["status"] == "PASS"
    assert result["checks"]["metadata_matches_local"] is True
    assert result["metadata_mismatches"] == []
    assert result["metadata_file"] == "zenodo/paper-01-preprint.json"
    # The fields that decide what the record says are all compared.
    for field in ("title", "description", "creators", "keywords",
                  "related_identifiers", "notes", "version", "license",
                  "upload_type", "publication_type", "access_right"):
        assert field in result["metadata_fields_compared"], field


def test_the_two_normalisations_do_not_hide_a_real_edit(monkeypatch, tmp_path):
    """A case-folded licence and a reordered tag list pass; content does not."""
    meta = _live_metadata("01")
    meta["keywords"] = list(reversed(meta["keywords"]))
    assert _verify_01(monkeypatch, tmp_path, meta)["status"] == "PASS"

    meta = _live_metadata("01")
    meta["license"] = "CC-BY-NC-4.0"
    result = _verify_01(monkeypatch, tmp_path, meta)
    assert result["status"] == "FAIL"
    assert [m["field"] for m in result["metadata_mismatches"]] == ["license"]


def test_verify_fails_when_a_field_is_edited_in_the_web_interface(
        monkeypatch, tmp_path):
    meta = _live_metadata("01")
    meta["title"] = "Developmental Structure Formation in Organica 1 (revised)"
    meta["description"] = "Edited in the web interface."
    result = _verify_01(monkeypatch, tmp_path, meta)
    assert result["status"] == "FAIL"
    assert result["checks"]["metadata_matches_local"] is False
    assert [m["field"] for m in result["metadata_mismatches"]] == [
        "description", "title"]
    assert result["metadata_mismatches"][1]["committed"] == \
        _committed("01")["title"]


def test_verify_fails_when_a_field_is_dropped_or_added(monkeypatch, tmp_path):
    meta = _live_metadata("01")
    del meta["notes"]
    meta["subjects"] = [{"subject": "other"}]
    result = _verify_01(monkeypatch, tmp_path, meta)
    assert result["status"] == "FAIL"
    assert [m["field"] for m in result["metadata_mismatches"]] == [
        "notes", "subjects"]
    assert result["metadata_mismatches"][0]["live"] == "<absent>"
    assert result["metadata_mismatches"][1]["committed"] == "<absent>"


def test_every_uncompared_field_is_named_with_its_reason(monkeypatch, tmp_path):
    """A field the audit cannot compare is reported, never silently skipped."""
    result = _verify_01(monkeypatch, tmp_path)
    named = {n["field"]: n["reason"] for n in result["metadata_not_compared"]}
    assert set(named) == set(zd.SERVER_ASSIGNED_METADATA) | {"communities"}
    assert all(named.values())
    assert "community" in named["communities"]

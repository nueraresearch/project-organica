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
                        lambda *a: _record(24836569, "v1.0.1"))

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
                        lambda *a: _record(24836569, "v1.0.1"))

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

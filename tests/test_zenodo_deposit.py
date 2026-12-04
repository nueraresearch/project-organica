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

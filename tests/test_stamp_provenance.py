"""An artifact stamped 0.16.0 must name its byte set, not only a checkout label.

Eleven committed artifacts record `engine_version 0.16.0`, `engine_commit
716da31`, `engine_sha256 25843ded...`.  The commit field is
`engine_stamp.pinned_commit()` -- the pin's `head_at_pin`, the commit checked
out when the 0.16.0 pin was taken -- and that commit's own tree declares
0.15.0.  The measured bytes are the 0.16.0 module file map, first committed at
`3e2412f`, and `25843ded...` is the digest over that map.

The dated `stamp_provenance` note records the reading in each artifact.  This
guard keeps it there and keeps it one text: a 0.16.0 artifact whose note is
missing, undated, names different bytes, or drifts from
`benchmarks.stamp_provenance.STAMP_PROVENANCE_0160` would send a reader back
to the wrong commit.

Reference: AGENTS.md rule 20 (a check that must be run beats a check that must
be remembered).
"""
from __future__ import annotations
LAYER = "static"  # benchmarks/test_layers.py: the module's execution layer

import json
from pathlib import Path

from benchmarks.stamp_provenance import (
    BYTES_0160, NOTE_DATE, STAMP_PROVENANCE_0160, markdown_problems, problems,
)

REPO = Path(__file__).resolve().parent.parent
DOCS = REPO / "docs"


def _records(path: Path) -> list[dict]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        return [doc]
    if isinstance(doc, list):
        return [row for row in doc if isinstance(row, dict)]
    return []


def stamped_records() -> list[tuple[str, dict]]:
    return [
        (str(path.relative_to(REPO)), record)
        for path in sorted(DOCS.rglob("*.json"))
        for record in _records(path)
        if record.get("engine_version") == "0.16.0"
        and record.get("engine_sha256") == BYTES_0160
    ]


def test_every_0160_artifact_records_where_its_bytes_are():
    records = stamped_records()
    assert records, "no 0.16.0 artifact was found; the guard would pass vacuously"
    failures = [(name, message) for name, record in records
                for message in problems(record)]
    assert failures == []


def test_every_note_is_the_one_shared_reading():
    records = stamped_records()
    assert len(records) == 11, f"the 0.16.0 set changed to {len(records)} artifacts"
    for name, record in records:
        assert record.get("stamp_provenance") == STAMP_PROVENANCE_0160, (
            f"{name}: stamp_provenance has drifted from the shared reading")


def test_the_guard_can_fire():
    good = {
        "engine_version": "0.16.0",
        "engine_sha256": BYTES_0160,
        "stamp_provenance": STAMP_PROVENANCE_0160,
    }
    assert problems(good) == []

    missing = dict(good)
    missing.pop("stamp_provenance")
    assert problems(missing)

    drifted = json.loads(json.dumps(good))
    drifted["stamp_provenance"]["bytes_digest"] = "0" * 64
    assert problems(drifted)

    undated = json.loads(json.dumps(good))
    undated["stamp_provenance"]["dated"] = "2026-12-11"
    assert problems(undated)

    # A record on another byte set is out of this guard's scope, not a failure.
    other = dict(good, engine_sha256="d4eeefcf" + "0" * 56)
    assert problems(other) == []
    assert NOTE_DATE == STAMP_PROVENANCE_0160["dated"]


def test_every_markdown_mention_carries_the_reading():
    """The prose copies the reading too; a commit quoted alone is the drift."""
    found = markdown_problems(REPO)
    assert found == [], "\n".join(found)


def test_the_markdown_guard_can_fire():
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bare = root / "bare.md"
        bare.write_text("The record's stamp names engine_commit 716da31.\n",
                        encoding="utf-8")
        assert markdown_problems(root), "a bare commit mention was not caught"

        # The same sentence with the reading beside it is what the guard wants.
        bare.write_text(
            "The record's stamp names engine_commit 716da31, the pin's checkout; "
            "the hashed bytes are the map at 3e2412f.\n", encoding="utf-8")
        assert markdown_problems(root) == []

        # The full 40-character hash is judged by the same rule.
        full = root / "full.md"
        full.write_text("head_at_pin is 716da31be3f304715c3ecbd4063dcac44abb54e1\n",
                        encoding="utf-8")
        assert markdown_problems(root), "the long hash form was not caught"

        # A mention whose reading sits in another block is still a failure.
        split = root / "split.md"
        split.write_text("A quote of 716da31.\n\nThe bytes are the map at 3e2412f.\n",
                         encoding="utf-8")
        assert markdown_problems(root), "a reading in another paragraph was accepted"

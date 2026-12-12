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
    BYTES_0160, GUARD_ALLOW, NOTE_DATE, PIN_CHECKOUT, READING_COMMIT,
    STAMP_PROVENANCE_0160, problems, prose_problems,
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


def test_every_prose_mention_carries_the_reading():
    """The prose copies the reading too; a commit quoted alone is the drift."""
    found = prose_problems(REPO)
    assert found == [], "\n".join(found)


def test_the_quote_guard_can_fire():
    import tempfile

    long_hash = STAMP_PROVENANCE_0160["recorded"]
    short = READING_COMMIT[:7]

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        counter = iter(range(100))

        def judged(name: str, text: str) -> list[str]:
            """One file in its own directory, so a case cannot see another."""
            case = base / f"c{next(counter)}"
            case.mkdir()
            (case / name).write_text(text, encoding="utf-8")
            return prose_problems(case)

        assert judged("bare.md", f"The stamp names engine_commit {PIN_CHECKOUT}.\n"), (
            "a bare markdown mention was not caught")

        # The same sentence with the reading beside it is what the guard wants.
        assert judged(
            "ok.md",
            f"The stamp names engine_commit {PIN_CHECKOUT}, the pin's checkout; "
            f"the hashed bytes are the map at {short}.\n") == []

        # The full 40-character hash is judged by the same rule.
        assert judged("full.md", f"head_at_pin is {long_hash}\n"), (
            "the long hash form was not caught")

        # A mention whose reading sits in another block is still a failure.
        assert judged("split.md",
                      f"A quote of {PIN_CHECKOUT}.\n\nThe bytes are the map at "
                      f"{short}.\n"), "a reading in another paragraph was accepted"

        # A table has no blank line between its rows, so rows are the blocks: a
        # reading in one row must not excuse a mention in the next.
        header = "| artifact | engine_commit | note |\n| --- | --- | --- |\n"
        assert judged(
            "rows_split.md",
            header + f"| a.json | {PIN_CHECKOUT} | see the row below |\n"
                     f"| b.json | {short} | the reading |\n",
        ), "a reading in one table row excused a mention in another"

        assert judged(
            "rows_ok.md",
            header + f"| a.json | {PIN_CHECKOUT} | the pin's checkout; the bytes "
                     f"are the map at {short} |\n",
        ) == [], "a table row carrying its own reading was refused"

        # A note string is judged like a page: this is where the drift began.
        assert judged("note.py",
                      f'NOTE = "re-pinned from 0.16.0/{PIN_CHECKOUT}"\n'), (
            "a bare Python note string was not caught")

        assert judged(
            "note_ok.py",
            f'NOTE = ("re-pinned from 0.16.0, whose stamp records {PIN_CHECKOUT}"\n'
            f'        ": the pin\'s checkout; the bytes are the map at {short}")\n',
        ) == [], "a Python note with the reading was refused"

        # The exact form that drifted: version glued to checkout as one label,
        # with the reading further along the same sentence, so a presence test
        # alone would pass it.
        assert judged(
            "glued.py",
            f'NOTE = "re-pinned (from 0.16.0/{PIN_CHECKOUT}) onto {short}"\n',
        ), "the glued version/checkout label was not caught"

        # A comment is quoted text too.
        assert judged("comment.py", f"# stamped {PIN_CHECKOUT}\nX = 1\n"), (
            "a bare Python comment was not caught")

        # A fixture written to fail needs the marker, and the marker must work.
        assert judged("allowed.py",
                      f"# {GUARD_ALLOW} -- fixture\nX = '{PIN_CHECKOUT}'\n") == [], (
            "the marker did not exempt a group")

        # A file the rule cannot read is a failure, not a pass.
        broken = judged("broken.py", f'X = """stamp {PIN_CHECKOUT}\n')
        assert broken and "cannot tokenize" in broken[0], (
            "an unreadable Python file passed silently")

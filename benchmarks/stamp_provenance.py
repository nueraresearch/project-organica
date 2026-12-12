"""The dated reading of the 0.16.0 artifacts' `engine_commit` field.

Eleven committed artifacts record `engine_version 0.16.0`, `engine_commit
716da31...`, `engine_sha256 25843ded...`.  The commit field is
`engine_stamp.pinned_commit()` -- the pin's `head_at_pin`, the commit checked
out when the 0.16.0 pin was taken -- and that commit's own tree declares
0.15.0.  The measured bytes are the 0.16.0 module file map, first committed at
`3e2412f`, and `25843ded...` is the digest over that map.

The note below is written into every 0.16.0 artifact, so a reader does not have
to reconstruct the reading from git.  It is one text, not eleven: the Stage B
preflight writes it, the A1 denominator audit writes it, and
`tests/test_stamp_provenance.py` fails if an artifact's copy drifts from it.
Nothing here re-measures or re-stamps an artifact; the note reads a field that
was already there.

The same reading has to sit beside the commit in the prose, not only in the
artifacts: `markdown_problems` reads every `.md` file and refuses a mention of
`716da31` whose own paragraph or table row does not carry `3e2412f`.

Verified 2026-12-10: all 14 hashes in `docs/engine_pin.json` at `3e2412f`
match that tree file by file, and the `716da31` tree digests differently.
"""
from __future__ import annotations

from pathlib import Path

#: The date the reading was taken and added to the artifacts.
NOTE_DATE = "2026-12-10"

#: The pin's checkout, as documents quote it: a seven-character prefix that
#: also matches the full 40-character hash.
PIN_CHECKOUT = "716da31"

#: The first commit that holds the 0.16.0 bytes; the mention above needs it.
READING_COMMIT = "3e2412f98663dab4765c4660f6df38bdbb5acac3"

#: Directories a document scan must not walk into.
SKIP_DIRS = frozenset({".git", ".scratch", "node_modules", "__pycache__",
                       ".venv", "venv"})

#: The canonical digest over the 0.16.0 module file map.
BYTES_0160 = "25843ded68f50e90ad04bd80df4ade86f57d31eb7ed61ef77d6d7f4fedfe4236"

#: The note every artifact stamped on those bytes carries.
STAMP_PROVENANCE_0160 = {
    "dated": NOTE_DATE,
    "field": "engine_commit",
    "recorded": "716da31be3f304715c3ecbd4063dcac44abb54e1",
    "what_the_field_means":
        "the commit checked out when the 0.16.0 pin was taken (docs/engine_pin.json "
        "-> head_at_pin), not the commit that first holds the hashed bytes. "
        "engine_stamp.pinned_commit() copies that field.",
    "where_the_bytes_are":
        "the 14 module hashes recorded in docs/engine_pin.json at 3e2412f (version "
        "0.16.0, pinned 2026-11-20). Each of the 14 matches the organica/ file at "
        "3e2412f, and the digest over that file map is bytes_digest.",
    "why_the_label_differs":
        "the 0.16.0 bytes were in the working tree when the pin was taken on 716da31 "
        "and were committed in 3e2412f, so 716da31's own tree declares 0.15.0 and "
        "carries the pre-0.16.0 sleep_extraction.py (its map digests to "
        "head_tree_digest). 3e2412f's parent is 0.15.0, so 3e2412f is the first "
        "commit with these bytes.",
    "bytes_digest": BYTES_0160,
    "first_commit_with_these_bytes":
        "3e2412f98663dab4765c4660f6df38bdbb5acac3",
    "head_tree_digest":
        "d4eeefcfabe6a947db7715d3c50b1053d6a4fa4f0eccfa8ad622dbfe13540711",
    "not_changed":
        "engine_version, engine_commit, engine_sha256 and every cell, onset and "
        "figure in this artifact are left as measured. This note corrects the "
        "reading of the commit field, not a measurement, and the artifact is not "
        "regenerated on another build.",
    "evidence": [
        "git show 3e2412f:docs/engine_pin.json",
        "git rev-parse 3e2412f:organica/sleep_extraction.py",
        "git show 716da31:organica/sleep_extraction.py",
        "sha256 over json.dumps(pin['files'], sort_keys=True, separators=(',', ':'))",
    ],
}


def problems(record: dict) -> list[str]:
    """The note must exist and must name the artifact's own bytes.

    Only a record on the 0.16.0 byte set is judged: another build's stamp is not
    this reading's subject.
    """
    if (record.get("engine_version") != "0.16.0"
            or record.get("engine_sha256") != BYTES_0160):
        return []
    note = record.get("stamp_provenance") or {}
    if not note:
        return ["no stamp_provenance note: the commit field's meaning is unrecorded"]
    out: list[str] = []
    if note.get("bytes_digest") != record.get("engine_sha256"):
        out.append("stamp_provenance.bytes_digest does not name the artifact's "
                   "engine_sha256: the note and the stamp describe different bytes")
    if note.get("dated") != NOTE_DATE:
        out.append(f"stamp_provenance carries no dated correction ({NOTE_DATE})")
    if not note.get("first_commit_with_these_bytes"):
        out.append("stamp_provenance names no commit that holds the bytes")
    return out


def _blocks(text: str) -> list[tuple[int, str]]:
    """The text's paragraphs: a line number and the lines around it.

    A blank line ends a block, so a table row and a paragraph are each judged on
    their own.  A mention outside its reading's block is the drift this guards.
    """
    lines = text.splitlines()
    out: list[tuple[int, str]] = []
    start = 0
    for i in range(len(lines) + 1):
        if i == len(lines) or not lines[i].strip():
            if i > start:
                out.append((start + 1, "\n".join(lines[start:i])))
            start = i + 1
    return out


def markdown_problems(root: Path) -> list[str]:
    """A markdown mention of the pin's checkout must carry the reading.

    A page that quotes `716da31` and stops there invites the reader to call that
    commit the 0.16.0 build.  The reading -- that the measured bytes are the
    0.16.0 file map first committed at `3e2412f` -- must be in the same
    paragraph or table row, so it cannot drift away from the commit it explains.
    """
    out: list[str] = []
    for path in sorted(Path(root).rglob("*.md")):
        if SKIP_DIRS & set(path.parts):
            continue
        where = path.relative_to(root) if path.is_relative_to(root) else path
        for line_no, block in _blocks(path.read_text(encoding="utf-8",
                                                     errors="replace")):
            if PIN_CHECKOUT in block and READING_COMMIT[:7] not in block:
                out.append(
                    f"{where}:{line_no}: {PIN_CHECKOUT} is quoted without the "
                    f"reading ({READING_COMMIT[:7]}); the mention must say which "
                    "commit holds the hashed bytes, or a reader takes the "
                    "checkout for the 0.16.0 build")
    return out

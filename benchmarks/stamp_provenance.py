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

Verified 2026-12-10: all 14 hashes in `docs/engine_pin.json` at `3e2412f`
match that tree file by file, and the `716da31` tree digests differently.
"""
from __future__ import annotations

#: The date the reading was taken and added to the artifacts.
NOTE_DATE = "2026-12-10"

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

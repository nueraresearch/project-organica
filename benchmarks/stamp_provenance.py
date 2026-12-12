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
artifacts: `prose_problems` reads every `.md` file and the quoted text of every
`.py` file, and refuses a mention of `716da31` whose own paragraph or table row
does not carry `3e2412f`.  The first place that drifted was a `note` string in
`benchmarks/stage_b_world_clock_arm.py`, so a rule that read only markdown
would have missed it.

Verified 2026-12-10: all 14 hashes in `docs/engine_pin.json` at `3e2412f`
match that tree file by file, and the `716da31` tree digests differently.
"""
from __future__ import annotations

import io
import tokenize
from pathlib import Path

#: The date the reading was taken and added to the artifacts.
NOTE_DATE = "2026-12-10"

#: provenance-guard: allow -- this is the literal the guard looks for, so it
#: cannot carry the reading itself.
#: The pin's checkout, as prose quotes it: a seven-character prefix that also
#: matches the full 40-character hash.
PIN_CHECKOUT = "716da31"

#: The first commit that holds the 0.16.0 bytes; the mention above needs it.
READING_COMMIT = "3e2412f98663dab4765c4660f6df38bdbb5acac3"

#: Directories a prose scan must not walk into.
SKIP_DIRS = frozenset({".git", ".scratch", "node_modules", "__pycache__",
                       ".venv", "venv"})

#: A string or comment may opt out of the quote rule with this marker, and only
#: with a stated reason.  A fixture written to fail the guard needs it.
GUARD_ALLOW = "provenance-guard: allow"

#: provenance-guard: allow -- this comment quotes the drifted label to name it.
#: The version glued to the checkout as one label.  The plan's note read
#: "re-pinned ... (from 0.16.0/716da31)", which names the checkout as the build,
#: and it is wrong even when `3e2412f` stands elsewhere in the same sentence.
GLUED_LABEL = "0.16.0/" + PIN_CHECKOUT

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


def _is_table_row(line: str) -> bool:
    """A markdown table row, which the guard judges on its own."""
    return line.lstrip().startswith("|")


def _blocks(text: str) -> list[tuple[int, str]]:
    """The text's paragraphs: a line number and the lines of the block.

    A blank line ends a block, so a paragraph is judged whole.  A table has no
    blank line between its rows, so a run of rows would otherwise be one block
    and a reading in one row would excuse a mention in another; each row is
    therefore a block of its own.  A mention outside its reading's block is the
    drift this guards.
    """
    out: list[tuple[int, str]] = []
    current: list[str] = []
    start = 1

    def flush() -> None:
        if current:
            out.append((start, "\n".join(current)))
            current.clear()

    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            flush()
            start = line_no + 1
            continue
        if _is_table_row(line):
            flush()
            out.append((line_no, line))
            start = line_no + 1
            continue
        if not current:
            start = line_no
        current.append(line)
    flush()
    return out


def _py_groups(text: str) -> list[tuple[int, str]]:
    """The quoted text of a Python file: runs of adjacent strings and comments.

    Adjacent tokens are joined because a note is often written as implicit
    concatenation, and one fragment alone would misreport where the reading is.
    A file that cannot be tokenized gives a `ValueError`, never a silent pass.
    """
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError) as exc:
        raise ValueError(f"cannot tokenize: {exc}") from exc
    out: list[list] = []
    for tok in tokens:
        if tok.type not in (tokenize.STRING, tokenize.COMMENT):
            continue
        if out and tok.start[0] <= out[-1][1] + 1:
            out[-1][1] = tok.end[0]
            out[-1][2].append(tok.string)
        else:
            out.append([tok.start[0], tok.end[0], [tok.string]])
    return [(int(group[0]), "\n".join(group[2])) for group in out]


def _judge(where: Path, line_no: int, block: str, out: list[str]) -> None:
    if GUARD_ALLOW in block:
        return
    if PIN_CHECKOUT in block and READING_COMMIT[:7] not in block:
        out.append(
            f"{where}:{line_no}: {PIN_CHECKOUT} is quoted without the reading "
            f"({READING_COMMIT[:7]}); the mention must say which commit holds "
            "the hashed bytes, or a reader takes the checkout for the 0.16.0 "
            "build")
    elif GLUED_LABEL in block:
        out.append(
            f"{where}:{line_no}: {GLUED_LABEL} writes the version and the "
            "checkout as one label; the checkout is the pin's head, not the "
            f"commit that holds the 0.16.0 bytes ({READING_COMMIT[:7]})")


def prose_problems(root: Path) -> list[str]:
    """Every mention of the pin's checkout must carry the reading beside it.

    Markdown, and the quoted text of Python files: a page that quotes `716da31`
    and stops invites the reader to call that commit the 0.16.0 build, and a
    docstring, a note string or a comment does the same.  The reading -- that
    the measured bytes are the 0.16.0 file map first committed at `3e2412f` --
    must be in the same paragraph or in the same table row, and a table row is
    one block, so the reading cannot drift away from the commit it explains.
    """
    out: list[str] = []
    for path in sorted(Path(root).rglob("*")):
        if SKIP_DIRS & set(path.parts) or path.suffix not in (".md", ".py"):
            continue
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if PIN_CHECKOUT not in text:
            continue
        where = path.relative_to(root) if path.is_relative_to(root) else path
        if path.suffix == ".py":
            try:
                groups = _py_groups(text)
            except ValueError as exc:
                out.append(f"{where}: {exc}; the quote rule cannot read this "
                           "file, so it cannot pass it")
                continue
        else:
            groups = _blocks(text)
        for line_no, group in groups:
            for offset, block in _blocks(group):
                _judge(where, line_no + offset - 1, block, out)
    return out

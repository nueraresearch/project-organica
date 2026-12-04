"""Assemble the Zenodo upload set, in one place, with the order to upload it in.

    python -m benchmarks.zenodo_upload           # build zenodo-upload/
    python -m benchmarks.zenodo_upload --check   # verify it against the bundles

The upload set is a copy, not a new artifact: every file is taken from the
deposit bundles ``benchmarks/deposit_bundle.py`` builds, and every checksum here
is the bundle's own.  The point is that the five bundles, their metadata records
and the order to upload them stop living in three different places -- the
bundle builder, ``zenodo/*.json`` and `docs/ZENODO-DEPOSIT.md` -- on the day
someone is copying files into a web form.

The order is not cosmetic, and it is the software record first.  Publishing a
GitHub release at the deposit commit mints that record in one action, so it is
citable the same day; its ``isDocumentedBy`` links to the three papers are added
afterwards, because a published record's metadata stays editable while its files
do not.  The reproduction bundle is not a record of its own: its
``REPRODUCE.md`` and ``ENVIRONMENT.json`` are attached to each paper, which is
what the checklist says at the step where it matters.

The output directory is gitignored: it is a payload for a web form, and a
committed second copy of the PDFs could drift from the sources they were built
from.  ``--check`` recomputes every checksum, so a set that was edited by hand
is caught rather than uploaded.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import shutil
import sys
from pathlib import Path

try:
    from benchmarks import deposit_bundle, engine_stamp
except ImportError:  # run as a script from the repository root
    import deposit_bundle  # type: ignore
    import engine_stamp  # type: ignore

REPO = Path(__file__).resolve().parent.parent
DEPOSIT = deposit_bundle.OUT
OUT = REPO / "zenodo-upload"
METADATA = REPO / "zenodo"

#: The upload order, and the directory each record's files are copied into.
ORDER = ("software", "paper-01", "paper-02", "paper-07",
         deposit_bundle.REPRODUCTION)

TITLES = {
    "paper-01": "Paper 01 — Developmental Structure Formation in Organica 1",
    "paper-02": "Paper 02 — Reconstructing Evidence and Selection from Organica's "
                "Surviving State",
    "paper-07": "Paper 07 — When the Architecture's Own Theory Fails",
    "software": "Software record — Project Organica v%s",
    deposit_bundle.REPRODUCTION: "Reproduction bundle (attached to each paper, "
                                 "not published as a record)",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _metadata_path(record: str, version: str) -> Path:
    if record == "software":
        return METADATA / ("software-v%s.json" % version)
    return METADATA / ("%s-preprint.json" % record)


def _fields(path: Path) -> list[tuple[str, str]]:
    """The metadata fields a depositor has to enter, in form order."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    meta = payload.get("metadata", payload)
    rows: list[tuple[str, str]] = []
    for key in ("upload_type", "publication_type", "access_right", "license"):
        if meta.get(key):
            rows.append((key, str(meta[key])))
    rows.append(("title", str(meta.get("title", ""))))
    creators = meta.get("creators", [])
    rows.append(("creators", "; ".join(
        "%s (%s, ORCID %s)" % (c.get("name"), c.get("affiliation", ""),
                               c.get("orcid", ""))
        for c in creators)))
    try:
        where = path.relative_to(REPO).as_posix()
    except ValueError:  # a metadata file outside this tree (tests, a copy)
        where = path.name
    rows.append(("description", "paste from %s (%d characters)"
                 % (where, len(meta.get("description", "")))))
    rows.append(("keywords", ", ".join(meta.get("keywords", []))))
    related = meta.get("related_identifiers", [])
    rows.append(("related identifiers", "; ".join(
        "%s (%s)" % (r.get("identifier"), r.get("relation")) for r in related)
        or "none"))
    return rows


def _record_files(manifest: dict, record: str) -> list[Path]:
    return [DEPOSIT / record / entry["key"]
            for entry in manifest["records"][record]["files"]]


def build() -> dict:
    manifest_path = DEPOSIT / "MANIFEST.json"
    if not manifest_path.is_file():
        raise SystemExit(
            "%s does not exist. Build the deposit first:\n"
            "  python -m benchmarks.paper_build" % manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    version = manifest["software_version"]

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "metadata").mkdir()

    records: dict[str, dict] = {}
    for index, record in enumerate(ORDER, start=1):
        directory = OUT / ("%02d-%s" % (index, record))
        directory.mkdir()
        files = []
        for source in _record_files(manifest, record):
            target = directory / source.name
            shutil.copy2(source, target)
            files.append({"path": target.relative_to(OUT).as_posix(),
                          "bytes": target.stat().st_size,
                          "sha256": sha256(target),
                          "record": record})
        metadata = _metadata_path(record, version)
        meta_copy = None
        if metadata.is_file():
            meta_copy = OUT / "metadata" / metadata.name
            shutil.copy2(metadata, meta_copy)
        records[record] = {
            "directory": directory.name,
            "files": files,
            "metadata": ("metadata/%s" % metadata.name
                         if meta_copy else None),
        }

    payload = {
        "kind": "zenodo_upload_set",
        "generated": datetime.date.today().isoformat(),
        "software_version": version,
        "software_commit": manifest["software_commit"],
        "software_tag_cut": bool(manifest.get("software_tag_cut")),
        "records": records,
        "files": [entry for record in records.values() for entry in record["files"]],
    }
    # Stamped like every other generated artifact in this repository: the set
    # says which build produced it, so a manifest found later can be placed.
    (OUT / "MANIFEST.json").write_text(
        json.dumps(engine_stamp.stamp(payload), indent=1, sort_keys=True) + "\n",
        encoding="utf-8")
    (OUT / "README.md").write_text(render_checklist(payload), encoding="utf-8")
    return payload


def render_checklist(payload: dict) -> str:
    version = payload["software_version"]
    commit = payload["software_commit"]
    published = bool(payload.get("software_tag_cut"))
    headings = {
        "software": ("Step 1 — the software record (already published)"
                     if published else
                     "Step 1 — the software record (a GitHub release)"),
        "paper-01": "Step 2 — Paper 01",
        "paper-02": "Step 3 — Paper 02",
        "paper-07": "Step 4 — Paper 07",
        deposit_bundle.REPRODUCTION: "Step 5 — the reproduction files",
    }
    lines: list[str] = [
        "# Zenodo upload set — the software record, then Papers 01, 02 and 07",
        "",
        "Generated by `python -m benchmarks.zenodo_upload` on %s from the deposit"
        % payload["generated"],
        "bundles. Software record: **v%s**, commit `%s`%s."
        % (version, commit, " (the `v%s` tag)" % version if published else ""),
        "Every checksum in `MANIFEST.json` is the bundle's own.",
        "",
        "## Publish in this order",
        "",
    ]
    if published:
        lines += [
            "The software record **already exists**: `v%s` is tagged at `%s`," % (version, commit),
            "and the GitHub release at that commit minted it. Minting another record",
            "at the same commit would create a second, competing v%s. `01-software/`" % version,
            "below is the archive of that same commit, with its checksums: use it to",
            "verify what the record holds, not to publish again. Its `isDocumentedBy`",
            "links to the papers are added at step 6, once their DOIs exist — a",
            "published record's metadata stays editable, while a file cannot be",
            "changed after upload.",
            "`05-reproduction/` is **not** a record: its `REPRODUCE.md` and",
            "`ENVIRONMENT.json` are attached to each paper at step 5.",
            "",
        ]
    else:
        lines += [
            "The software record goes first: publishing a GitHub release at the",
            "deposit commit mints it in one action, and it is citable that day.",
            "Its `isDocumentedBy` links to the papers are added at step 6, once",
            "their DOIs exist — a published record's metadata stays editable,",
            "so a link can wait, while a file cannot be changed after upload.",
            "`05-reproduction/` is **not** a record: its `REPRODUCE.md` and",
            "`ENVIRONMENT.json` are attached to each paper at step 5.",
            "",
        ]
    for record in ORDER:
        info = payload["records"][record]
        lines += ["### %s" % headings[record], ""]
        if record == deposit_bundle.REPRODUCTION:
            lines += [
                "Do not publish this as a record. Open each published paper,",
                "choose **Edit**, and add these two files:",
                "",
            ]
            for entry in info["files"]:
                lines.append("- `%s` (%d bytes, `sha256:%s`)"
                             % (Path(entry["path"]).name, entry["bytes"],
                                entry["sha256"]))
            lines += ["", "Then publish the edit.", ""]
            continue
        if record == "software":
            if published:
                lines += [
                    "Do not publish a release or a record for **v%s** again: it is" % version,
                    "published, and a record's files cannot be replaced. The archive in",
                    "`%s/` is taken from the same commit (`%s`), so its" % (info["directory"], commit),
                    "`SHA256SUMS` let a reader confirm what the record holds.",
                    "`%s/` is also the manual fallback if a record ever has to be" % info["directory"],
                    "recreated for an unrelated reason — an owner decision, not a step",
                    "in this checklist (`docs/RELEASE-RUNBOOK.md` §3).",
                    "",
                ]
            else:
                lines += [
                    "This record is minted by the Zenodo GitHub app when a release is",
                    "published at commit `%s`, using the repository's root" % commit,
                    "`.zenodo.json`. The files in",
                    "`%s/` are the manual fallback: upload them through the form" % info["directory"],
                    "only if the record is created by hand instead — which of the two",
                    "applies, and the commit a tag must name, is `docs/RELEASE-RUNBOOK.md`",
                    "§3.",
                    "",
                ]
        lines += ["Files — `%s/`:" % info["directory"], ""]
        for entry in info["files"]:
            lines.append("- `%s` (%d bytes)" % (Path(entry["path"]).name,
                                               entry["bytes"]))
        label = ("Metadata (manual fallback only)" if record == "software"
                 else "Metadata")
        lines += ["", "%s — `%s`:" % (label, info["metadata"]), "",
                  "| field | value |", "|---|---|"]
        for key, value in _fields(OUT / info["metadata"]):
            lines.append("| %s | %s |" % (key, value.replace("|", "\\|")))
        lines += [""]
        if record == "software":
            if published:
                lines += [
                    "Then copy the record's **existing** version and concept DOIs",
                    "from its Zenodo page; they are needed at step 6. Nothing is",
                    "published here.",
                    "",
                ]
            else:
                lines += [
                    "Then publish the release and copy **both** DOIs it mints: the",
                    "version DOI for this tree and the concept DOI for the project.",
                    "The paper links are added at step 5.",
                    "",
                ]
        else:
            lines += ["Then **Publish** and copy the DOI. It is needed at step 5.",
                      ""]
    lines += [
        "### Step 6 — after every DOI exists",
        "",
        "1. Edit the software record: add the three paper DOIs under **Related",
        "   identifiers**, relation `isDocumentedBy`. It is already published, and",
        "   its metadata stays editable.",
        "2. Confirm each paper record carries the software DOI as `isSupplementedBy`",
        "   (the metadata table above lists it).",
        "3. Record the three paper DOIs in `papers/README.md`, the manual's action 10",
        "   and `CHANGELOG.md`.",
        "4. Fix the ORCID record's GitHub URL: it still points at",
        "   `github.com/nuerainc`, and the live organization is",
        "   `github.com/nueraresearch`.",
        "",
        "### Before the first upload",
        "",
        "Zenodo publication is irreversible: a published record can be edited but",
        "not deleted by the depositor. Check the file names against",
        "`MANIFEST.json` in this directory before pressing Publish, and confirm",
        "the access level reads **Open** on every record.",
        "",
    ]
    return "\n".join(lines)


def check() -> list[str]:
    manifest_path = OUT / "MANIFEST.json"
    if not manifest_path.is_file():
        return ["no upload set at %s; build it with python -m benchmarks.zenodo_upload"
                % OUT]
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems: list[str] = []
    for entry in payload["files"]:
        path = OUT / entry["path"]
        if not path.is_file():
            problems.append("missing: %s" % entry["path"])
        elif sha256(path) != entry["sha256"]:
            problems.append("checksum differs from the bundle: %s" % entry["path"])
    readme = OUT / "README.md"
    if not readme.is_file():
        problems.append("missing: README.md")
        return problems
    text = readme.read_text(encoding="utf-8")
    tagged = deposit_bundle.release_commit(payload.get("software_version", ""))
    if tagged and tagged == payload.get("software_commit"):
        if ("when a release is published at commit" in text
                or "mints it in one action" in text):
            problems.append(
                "the software record is already published at %s, but README.md "
                "tells the reader to mint one; rebuild with "
                "python -m benchmarks.zenodo_upload" % tagged)
        if "already published" not in text:
            problems.append(
                "README.md does not say the software record at %s already exists; "
                "rebuild with python -m benchmarks.zenodo_upload" % tagged)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify an existing upload set; build nothing")
    args = parser.parse_args(argv)

    if args.check:
        problems = check()
        if problems:
            for line in problems:
                print("problem: %s" % line)
            print("fix: python -m benchmarks.zenodo_upload")
            return 1
        print("upload set is current: every checksum matches the bundles")
        return 0

    payload = build()
    print("upload set: %s" % OUT)
    for record in ORDER:
        info = payload["records"][record]
        print("  %-32s %2d file(s)" % (info["directory"], len(info["files"])))
    print("  %-32s %2d file(s)" % ("metadata", len(list((OUT / "metadata").iterdir()))))
    print("checklist: %s" % (OUT / "README.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

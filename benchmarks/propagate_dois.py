"""Propagate Zenodo paper DOIs into the project's documentation.

After a successful publish, the four documents that cite paper DOIs
(``papers/README.md``, ``CITATION.cff``, ``CHANGELOG.md``,
``docs/USER-MANUAL.md``) need to be kept in sync with the new version and
concept DOIs.  Doing this by hand is error-prone and is the step most often
left half-done.

Usage::

    # Preview what would change (default — no writes)
    python -m benchmarks.propagate_dois

    # Preview + apply
    python -m benchmarks.propagate_dois --apply

    # CI gate: exit non-zero if any file is out of sync
    python -m benchmarks.propagate_dois --check

    # Register a freshly published version and add its DOI block
    python -m benchmarks.propagate_dois --add-version v1.0.2 \\
        --description "patch-level corrections: ..." --apply

The script reads ``zenodo/latest_depositions.json`` for the latest published
version deposition ID per paper, fetches each record from Zenodo to obtain
its concept DOI, and computes the version DOI from the deposition ID.  No
mutations happen unless ``--apply`` is given; by default a unified diff is
printed for every file that would change.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import zenodo_deposit as zd  # noqa: E402

try:
    import sync_software_record as ssr  # noqa: E402
except Exception:  # pragma: no cover
    ssr = None

PAPERS = ("01", "02", "07")
PAPER_NAMES = {
    "01": "Paper 01 — Developmental Structure Formation in Organica 1",
    "02": "Paper 02 — Reconstructing Evidence and Selection from Organica's Surviving State",
    "07": "Paper 07 — When the Architecture's Own Theory Fails",
}

TARGETS = [
    REPO / "papers" / "README.md",
    REPO / "CITATION.cff",
    REPO / "CHANGELOG.md",
    REPO / "docs" / "USER-MANUAL.md",
]

SOFTWARE_VERSION_DOI = "10.5281/zenodo.24815247"
SOFTWARE_CONCEPT_DOI = "10.5281/zenodo.24815245"


def _token(env_name: str) -> str | None:
    return os.environ.get(env_name)


def fetch_concept_doi(version_doi: str, token: str | None) -> str:
    if ssr is not None:
        return ssr.concept_doi_for_version(version_doi, token=token)
    rid = version_doi.rsplit(".", 1)[-1]
    url = "https://zenodo.org/api/records/%s" % rid
    if token:
        url += "?access_token=" + urllib.parse.quote(token, safe="")
    with urllib.request.urlopen(url, timeout=30) as r:
        rec = json.loads(r.read().decode("utf-8"))
    cd = rec.get("conceptdoi") or rec.get("conceptDOI")
    if not cd:
        crid = rec.get("conceptrecid")
        if crid:
            cd = "10.5281/zenodo.%s" % crid
    if not cd:
        raise RuntimeError("no concept DOI for %s" % version_doi)
    return cd


def load_latest() -> dict:
    p = REPO / "zenodo" / "latest_depositions.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _deposition_id(entry) -> int | None:
    if isinstance(entry, bool):
        return None
    if isinstance(entry, int):
        return entry
    if isinstance(entry, str):
        try:
            return int(entry)
        except ValueError:
            return None
    if isinstance(entry, dict):
        for k in ("deposition_id", "deposition", "id", "dep_id",
                  "draft_id", "version_deposition"):
            if k in entry:
                return _deposition_id(entry[k])
    if isinstance(entry, (list, tuple)) and entry:
        return _deposition_id(entry[0])
    return None


def _concept_doi_from_tracker(pid: str, latest: dict) -> str | None:
    entry = latest.get(pid)
    if isinstance(entry, dict):
        for k in ("concept_doi", "conceptDOI", "concept", "conceptDoi"):
            if entry.get(k):
                return str(entry[k])
    if isinstance(entry, (list, tuple)) and len(entry) > 1 and entry[1]:
        return str(entry[1])
    for key in ("concept_dois", "conceptDOI", "conceptDois", "concepts"):
        sec = latest.get(key)
        if isinstance(sec, dict) and sec.get(pid):
            return str(sec[pid])
    for k in ("%s_concept_doi" % pid, "concept_doi_%s" % pid):
        if latest.get(k):
            return str(latest[k])
    return None


def compute_dois(token: str | None) -> dict[str, tuple[str, str, str]]:
    """Return {paper_id: (version_doi, concept_doi, version_label)}.

    version_label is read from the deposition metadata (e.g. "v1.0.1").
    """
    latest = load_latest()
    out: dict[str, tuple[str, str, str]] = {}
    for pid in PAPERS:
        dep_id = _deposition_id(latest.get(pid)) if isinstance(latest, dict) else None
        if dep_id is None:
            continue
        vdoi = "10.5281/zenodo.%s" % dep_id
        cdoi = _concept_doi_from_tracker(pid, latest)
        if not cdoi:
            cdoi = fetch_concept_doi(vdoi, token)
        # Prefer the version recorded in the local metadata file; fall back to
        # the live record, then to "latest".
        label = "latest"
        try:
            meta_path = REPO / "zenodo" / ("paper-%s-preprint.json" % pid)
            if meta_path.exists():
                local_meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if local_meta.get("version"):
                    label = local_meta["version"]
        except Exception:
            pass
        if label == "latest":
            try:
                status, body = zd.fetch_deposition(
                    "https://zenodo.org", token or "", latest[pid])
                if isinstance(body, dict):
                    label = body.get("metadata", {}).get("version") or label
            except Exception:
                pass
        out[pid] = (vdoi, cdoi, str(label))
    return out


# --------------------------------------------------------------------------- #
# Per-file transformations
# --------------------------------------------------------------------------- #

def _diff(path: Path, old: str, new: str) -> str:
    return "".join(difflib.unified_diff(
        old.splitlines(keepends=True), new.splitlines(keepends=True),
        fromfile=str(path.relative_to(REPO)), tofile=str(path.relative_to(REPO)),
    ))


def update_papers_readme(text: str, dois: dict[str, tuple[str, str]],
                         add_version: str | None, description: str | None) -> str:
    # Ensure the "software record (v0.16.0) is `...`" line matches (no-op if
    # already correct; software DOIs are stable).
    # Add a new revised-version block if requested and not already present.
    if not add_version:
        return text
    if add_version in text:
        # already present — do nothing
        return text
    # Build a new revised block from the latest DOIs.
    lines = ["", "**Revised %s versions published %s** (patch-level corrections%s). New DOIs:"
             % (add_version, date.today().isoformat(),
                (": " + description) if description else "."),
             ""]
    for pid in PAPERS:
        if pid not in dois:
            continue
        vdoi, _, label = dois[pid]
        lines.append("- Paper %s — `%s` — https://zenodo.org/records/%s (%s)"
                     % (pid, vdoi, vdoi.rsplit(".", 1)[-1], add_version))
    lines.append("")
    block = "\n".join(lines)
    # Insert after the last "Revised v..." block or after the v1.0.0 block.
    marker = "Each record carries both the paper bundle"
    if marker in text:
        text = text.replace(marker, block.lstrip("\n") + marker, 1)
    else:
        text = text.rstrip() + "\n" + block
    return text


def update_citation_cff(text: str, dois: dict[str, tuple[str, str]],
                        add_version: str | None, description: str | None) -> str:
    # Ensure each paper's *latest* DOI is present as an identifier entry.
    # Only add entries for DOIs not already in the file.
    if "keywords:" not in text:
        return text
    additions = []
    for pid in PAPERS:
        if pid not in dois:
            continue
        vdoi, _, label = dois[pid]
        if vdoi in text:
            continue
        additions.append(
            "  - type: doi\n"
            "    value: \"%s\"\n"
            "    description: \"%s (preprint, %s)\"\n"
            % (vdoi, PAPER_NAMES[pid], label))
    if not additions:
        return text
    insert = "".join(additions)
    text = text.replace("keywords:\n", insert + "keywords:\n", 1)
    return text


def update_changelog(text: str, dois: dict[str, tuple[str, str]],
                     add_version: str | None, description: str | None) -> str:
    if not add_version:
        return text
    # Append a bullet to the first "### Added" section if the version label
    # is not already mentioned there.
    marker = "### Added\n"
    if marker not in text:
        return text
    idx = text.find(marker)
    # find end of that section (next "### " or "## ")
    rest = text[idx + len(marker):]
    end_rel = len(rest)
    for probe in ("\n### ", "\n## "):
        p = rest.find(probe)
        if p != -1 and p < end_rel:
            end_rel = p
    section = rest[:end_rel]
    if add_version in section:
        return text
    bullet = ("- **Revised preprints (%s) deposited to Zenodo.** New DOIs: "
              % add_version)
    bullet += ", ".join("`%s`" % dois[pid][0] for pid in PAPERS if pid in dois)
    bullet += ".\n"
    new_text = text[:idx + len(marker)] + bullet + text[idx + len(marker):]
    return new_text


REVISION_LOG_MARKER = "<!-- zenodo:revision-log -->"


def update_user_manual(text: str, dois: dict[str, tuple[str, str, str]],
                       add_version: str | None, description: str | None) -> str:
    if not add_version:
        return text
    if REVISION_LOG_MARKER not in text:
        return text
    preceding = text.split(REVISION_LOG_MARKER, 1)[0]
    last_rows = [ln for ln in preceding.splitlines()
                 if ln.strip().startswith("|")]
    if last_rows and add_version in last_rows[-1]:
        return text
    doi_list = ", ".join("Paper %s — `%s`" % (pid, dois[pid][0])
                         for pid in PAPERS if pid in dois)
    desc = (" (%s)" % description) if description else ""
    row = ("| %s | **Revised preprints (%s) deposited to Zenodo.**%s "
           "New DOIs: %s. |\n") % (
        date.today().isoformat(), add_version, desc, doi_list)
    text = text.replace(REVISION_LOG_MARKER, row + REVISION_LOG_MARKER, 1)
    return text


TRANSFORMS = {
    "papers/README.md": update_papers_readme,
    "CITATION.cff": update_citation_cff,
    "CHANGELOG.md": update_changelog,
    "docs/USER-MANUAL.md": update_user_manual,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", choices=["sandbox", "production"],
                        default="production")
    parser.add_argument("--apply", action="store_true",
                        help="write changes (default: preview only)")
    parser.add_argument("--check", action="store_true",
                        help="exit non-zero if any file would change")
    parser.add_argument("--token", default=None)
    parser.add_argument("--papers", default="01,02,07")
    parser.add_argument("--add-version", default=None,
                        help="version label of a newly published revision "
                             "(e.g. v1.0.2); adds DOI blocks/entries")
    parser.add_argument("--description", default=None,
                        help="short description of the revision corrections")
    args = parser.parse_args(argv)

    env_config = {"sandbox": ("https://sandbox.zenodo.org", "ZENODO_SANDBOX_TOKEN"),
                  "production": ("https://zenodo.org", "ZENODO_TOKEN")}[args.environment]
    token = args.token or _token(env_config[1])

    try:
        dois = compute_dois(token)
    except Exception as exc:
        print("failed to compute DOIs: %s" % exc)
        return 2

    print("Latest paper DOIs:")
    for pid in PAPERS:
        if pid in dois:
            vdoi, cdoi, label = dois[pid]
            print("  Paper %s: version %s  concept %s  (%s)" % (pid, vdoi, cdoi, label))

    any_change = False
    for rel in ["papers/README.md", "CITATION.cff", "CHANGELOG.md",
                "docs/USER-MANUAL.md"]:
        path = REPO / rel
        old = path.read_text(encoding="utf-8")
        fn = TRANSFORMS[rel]
        new = fn(old, dois, args.add_version, args.description)
        if new == old:
            print("\n%s: no changes" % rel)
            continue
        any_change = True
        print("\n" + "=" * 70)
        print("DIFF: %s" % rel)
        print("=" * 70)
        print(_diff(path, old, new), end="")
        if args.apply:
            path.write_text(new, encoding="utf-8")
            print("(written)")

    if args.check:
        return 1 if any_change else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
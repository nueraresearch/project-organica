"""Create, populate and (optionally) publish Zenodo depositions for the
three Project Organica papers, using a personal access token.

    # Sandbox dry run (default — creates drafts, uploads files, does NOT publish)
    python -m benchmarks.zenodo_deposit --environment sandbox

    # Sandbox with publish (still sandbox, so safe to test the full flow)
    python -m benchmarks.zenodo_deposit --environment sandbox --publish

    # Production (creates drafts + uploads; review before publishing)
    python -m benchmarks.zenodo_deposit --environment production

    # Production with publish (IRREVERSIBLE — mints permanent DOIs)
    python -m benchmarks.zenodo_deposit --environment production --publish

Environment:
    ZENODO_SANDBOX_TOKEN  — for --environment sandbox
    ZENODO_TOKEN          — for --environment production

Each paper's deposit includes both the paper bundle (from
zenodo-upload/0N-paper-XX/) and the reproduction bundle (from
zenodo-upload/05-reproduction/), uploaded in one pass and published once.
Duplicate PDF filenames between the two bundles are skipped (the paper's
own PDF is already present). The repro bundle's SHA256SUMS is renamed to
SHA256SUMS.repro to avoid overwriting the paper's checksum file.

A production deposit mints a permanent DOI and cannot be deleted by the
depositor.  The script defaults to sandbox and requires --publish to
actually publish, so a bare run never mints a DOI.

Versioning workflow (newversion):
    Zenodo mints a new DOI for every published version.  By default this
    script creates a fresh, independent deposition (--force-new).  To create
    a new version that shares the same concept DOI as the previous one,
    use --new-version.  This calls Zenodo's
    POST /api/deposit/depositions/{id}/actions/newversion, which creates a
    draft copy of the previous deposition (metadata + files) under the same
    concept DOI.  The script then re-uploads all files (overwriting by
    name), updates metadata, and publishes — minting a new version DOI but
    keeping the concept DOI stable.

    The latest deposition ID per paper is tracked in
    zenodo/latest_depositions.json (committed, survives workspace resets).
    Use --prev-deposition to override the stored value.

    # Create a new version (shares concept DOI with previous)
    python -m benchmarks.zenodo_deposit --environment production \
        --new-version --publish

    # Force a fresh independent deposition instead
    python -m benchmarks.zenodo_deposit --environment production \
        --force-new --publish

Supersession of the pre-newversion records:
    The first three paper records (v1.0.0) and the revised ones (v1.0.1) sit in
    separate concept chains, because the revision was deposited before
    --new-version existed and created fresh depositions instead.  A published
    DOI cannot be un-minted, so the pair was declared in metadata on 2026-12-06
    -- `version: v1.0.0` / `v1.0.1` plus an `isObsoletedBy` / `obsoletes`
    relation pair, with the v1.0.1 record canonical.  Nothing here writes that
    declaration: it was a one-off repair, and --verify audits it so that a
    later edit which drops it fails the audit rather than passing unnoticed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ZENODO_DIR = REPO / "zenodo"
UPLOAD_DIR = REPO / "zenodo-upload"
REPRO_DIR = UPLOAD_DIR / "05-reproduction"
LATEST_DEPOSITIONS_FILE = REPO / "zenodo" / "latest_depositions.json"

# Map paper ID -> (bundle directory, metadata file, display name)
PAPERS: dict[str, dict] = {
    "01": {
        "bundle": UPLOAD_DIR / "02-paper-01",
        "metadata": ZENODO_DIR / "paper-01-preprint.json",
        "name": "Paper 01 — Developmental Structure Formation in Organica 1",
    },
    "02": {
        "bundle": UPLOAD_DIR / "03-paper-02",
        "metadata": ZENODO_DIR / "paper-02-preprint.json",
        "name": "Paper 02 — Reconstructing Evidence and Selection from Organica's Surviving State",
    },
    "07": {
        "bundle": UPLOAD_DIR / "04-paper-07",
        "metadata": ZENODO_DIR / "paper-07-preprint.json",
        "name": "Paper 07 — When the Architecture's Own Theory Fails",
    },
}

ENVIRONMENTS: dict[str, dict] = {
    "sandbox": {
        "base_url": "https://sandbox.zenodo.org",
        "token_env": "ZENODO_SANDBOX_TOKEN",
    },
    "production": {
        "base_url": "https://zenodo.org",
        "token_env": "ZENODO_TOKEN",
    },
}

# The v1.0.0 paper records were deposited ~24 minutes before the v1.0.1 revision,
# and that revision ran before this script supported Zenodo's actions/newversion:
# it created three fresh depositions instead of three new versions, so each paper
# ended up in two concept chains (/versions reports 1 in each) rather than one
# chain of two versions.  A published DOI cannot be un-minted, so the pair was
# declared in metadata on 2026-12-06; these constants are what --verify reads.
# The v1.0.1 record is canonical -- it carries the corrected files, and the
# software record's isDocumentedBy links already point at its concept DOIs.
SUPERSEDED: dict[str, dict] = {
    "01": {"superseded": 24835964, "canonical": 24836569},
    "02": {"superseded": 24835982, "canonical": 24836579},
    "07": {"superseded": 24836000, "canonical": 24836589},
}


# Files the reproduction bundle writes at build time.  ``ENVIRONMENT.json`` holds
# the build date, the Python version, the platform and the absolute toolchain
# paths; ``REPRODUCE.md`` substitutes those values into its text; and the repro
# ``SHA256SUMS`` (uploaded as ``SHA256SUMS.repro``) hashes both of them.  Their
# bytes are a property of the machine and the day, not of the sources, so a
# published copy can never equal a fresh build; --verify compares them for
# presence and names them as not compared, so a rebuild cannot report every
# record as failed and a missing file is still caught.
BUILD_STAMPED_FILES: tuple[str, ...] = (
    "ENVIRONMENT.json", "REPRODUCE.md", "SHA256SUMS.repro",
)

# Fields a record's metadata carries because Zenodo assigned them, not because
# the committed record names them: the DOI, its prereserved form, the
# publication date the publish minted and the publisher imprint.  --verify
# leaves them out of the metadata comparison and names them as such, so they
# cannot hide an edit to a field the committed JSON does decide.
SERVER_ASSIGNED_METADATA: tuple[str, ...] = (
    "doi", "prereserve_doi", "publication_date", "imprint_publisher",
)

# Fields the deposition API does not return, so an edit to them cannot be
# compared here.  Named rather than dropped: a check that silently ignores a
# field reads as a check that passed on it.  Community membership is set through
# a separate endpoint, and neither /api/deposit/depositions nor /api/records
# echoes it back.
NOT_RETURNED_METADATA: dict[str, str] = {
    "communities": "the API does not return community membership",
}

# Fields whose order carries no meaning, so a server-side reordering is not an
# edit.  Creator order is not in this set: the author order is the claim.
UNORDERED_METADATA: frozenset[str] = frozenset({"keywords", "related_identifiers"})


def _token(env_name: str) -> str | None:
    return os.environ.get(env_name)


def _api_url(base: str, path: str) -> str:
    return base + path


def _request(method: str, url: str, data: bytes | None = None,
             headers: dict | None = None, timeout: int = 120) -> tuple[int, dict | str]:
    req = urllib.request.Request(url, data=data, method=method,
                                headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(body) if body else {}
            except json.JSONDecodeError:
                return resp.status, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"message": body}
        return exc.code, parsed


def _auth_url(base: str, path: str, token: str) -> str:
    sep = "&" if "?" in path else "?"
    return base + path + sep + "access_token=" + urllib.parse.quote(token, safe="")


def create_deposition(base: str, token: str, metadata: dict) -> tuple[int, dict]:
    """Create a new deposition with the given metadata."""
    url = _auth_url(base, "/api/deposit/depositions", token)
    body = json.dumps({"metadata": metadata}).encode("utf-8")
    return _request("POST", url, data=body,
                    headers={"Content-Type": "application/json"})


def upload_file(base: str, token: str, bucket_url: str,
                filepath: Path, upload_name: str | None = None) -> tuple[int, dict, str | None]:
    """Upload a single file via the bucket URL.

    upload_name overrides the remote filename (used for SHA256SUMS.repro).
    Returns (http_status, response_body, server_checksum).
    server_checksum is the MD5 reported by Zenodo (without the 'md5:' prefix),
    or None if the response did not include one.
    """
    name = upload_name or filepath.name
    url = bucket_url + "/" + urllib.parse.quote(name, safe="") + \
        "?access_token=" + urllib.parse.quote(token, safe="")
    data = filepath.read_bytes()
    status, body = _request("PUT", url, data=data,
                            headers={"Content-Type": "application/octet-stream"})
    server_checksum = None
    if isinstance(body, dict):
        raw = body.get("checksum")
        if isinstance(raw, str):
            server_checksum = raw.removeprefix("md5:")
    return status, body, server_checksum


def publish_deposition(base: str, token: str, dep_id: int) -> tuple[int, dict]:
    """Publish a deposition (irreversible — mints DOI)."""
    url = _auth_url(base, "/api/deposit/depositions/%d/actions/publish" % dep_id,
                    token)
    return _request("POST", url)


def delete_deposition(base: str, token: str, dep_id: int) -> tuple[int, dict]:
    """Delete a deposition (only works for unpublished drafts)."""
    url = _auth_url(base, "/api/deposit/depositions/%d" % dep_id, token)
    return _request("DELETE", url)


def _record_doi(dep_id: int) -> str:
    return "10.5281/zenodo.%d" % dep_id


def _has_relation(meta: dict, relation: str, identifier: str) -> bool:
    """True when meta's related_identifiers carry this relation target."""
    for r in meta.get("related_identifiers") or []:
        if (r.get("relation") == relation
                and r.get("identifier") == identifier):
            return True
    return False


def get_git_commit() -> str | None:
    """Return the current HEAD commit SHA, or None if unavailable."""
    import subprocess
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(REPO), stderr=subprocess.DEVNULL, text=True,
        )
        return out.strip() or None
    except Exception:
        return None


def list_deposition_files(base: str, token: str, dep_id: int) -> list[dict]:
    """List the files attached to a deposition draft."""
    url = _auth_url(base, "/api/deposit/depositions/%d/files" % dep_id, token)
    status, body = _request("GET", url)
    if status != 200 or not isinstance(body, list):
        return []
    return body


def delete_deposition_file(base: str, token: str, self_url: str) -> tuple[int, dict | str]:
    """Delete a single file from a deposition draft (by its self URL)."""
    sep = "&" if "?" in self_url else "?"
    url = self_url + sep + "access_token=" + urllib.parse.quote(token, safe="")
    return _request("DELETE", url)


def new_version_deposition(base: str, token: str, prev_dep_id: int) -> tuple[int, dict]:
    """Create a new version of an existing published deposition.

    Uses Zenodo's newversion action, which creates a new draft deposition
    that shares the same concept DOI as the original.  The new draft is a
    copy of the original (metadata + files) and can then be edited,
    re-uploaded and published independently.
    """
    url = _auth_url(base, "/api/deposit/depositions/%d/actions/newversion"
                    % prev_dep_id, token)
    return _request("POST", url)


def load_latest_depositions() -> dict[str, int]:
    """Load the mapping of paper ID -> latest deposition ID."""
    if LATEST_DEPOSITIONS_FILE.exists():
        try:
            return json.loads(LATEST_DEPOSITIONS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_latest_depositions(data: dict[str, int]) -> None:
    """Persist the mapping of paper ID -> latest deposition ID."""
    LATEST_DEPOSITIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    LATEST_DEPOSITIONS_FILE.write_text(
        json.dumps(data, indent=2), encoding="utf-8")


def compute_md5(filepath: Path) -> str:
    """Compute the MD5 hex digest of a file."""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_metadata(metadata: dict) -> list[str]:
    """Structural checks that do not need the network."""
    problems: list[str] = []
    required = ("upload_type", "title", "creators", "description",
                "access_right", "license")
    for field in required:
        if not metadata.get(field):
            problems.append("missing required field: %s" % field)
    creators = metadata.get("creators") or []
    for i, c in enumerate(creators):
        if not c.get("name"):
            problems.append("creator %d has no name" % i)
    if metadata.get("description") and len(str(metadata["description"])) < 3:
        problems.append("description is too short")
    return problems


def _collect_files(bundle_dir: Path, repro_dir: Path) -> list[tuple[Path, str | None]]:
    """Collect files to upload: paper bundle first, then repro bundle.

    Returns a list of (filepath, upload_name_override) tuples.
    - Paper bundle files are uploaded with their original name.
    - Repro bundle files are uploaded with their original name, except:
      * PDFs whose filename already exists in the paper bundle are skipped.
      * SHA256SUMS is renamed to SHA256SUMS.repro to avoid overwriting
        the paper's checksum file.
    """
    paper_files = sorted(f for f in bundle_dir.iterdir() if f.is_file())
    paper_names = {f.name for f in paper_files}

    result: list[tuple[Path, str | None]] = []
    for f in paper_files:
        result.append((f, None))

    if repro_dir.is_dir():
        for f in sorted(repro_dir.iterdir()):
            if not f.is_file():
                continue
            # Rename SHA256SUMS to avoid overwriting the paper's checksum file
            if f.name == "SHA256SUMS":
                result.append((f, "SHA256SUMS.repro"))
                continue
            # Skip duplicate PDFs already in the paper bundle
            if f.name in paper_names:
                continue
            result.append((f, None))

    return result


def deposit_paper(base: str, token: str, paper_id: str,
                  publish: bool = False, dry_run: bool = False,
                  delete_after: bool = False,
                  new_version: bool = False,
                  prev_dep_id: int | None = None,
                  version: str | None = None,
                  commit_sha: str | None = None) -> dict:
    """Create, populate and optionally publish one paper deposition.

    Uploads both the paper bundle and the reproduction bundle in a single
    pass, then publishes once (minting a single DOI).
    """
    info = PAPERS[paper_id]
    bundle_dir = info["bundle"]
    meta_path = info["metadata"]

    result: dict = {"paper": paper_id, "name": info["name"]}

    # Load metadata
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))

    # Record the paper version and source commit in the deposition metadata.
    if version and not metadata.get("version"):
        metadata["version"] = version
    if commit_sha:
        note = "Source commit: %s" % commit_sha
        existing_notes = metadata.get("notes")
        if isinstance(existing_notes, str) and note not in existing_notes:
            metadata["notes"] = existing_notes.rstrip() + "\n" + note
        elif not isinstance(existing_notes, str):
            metadata["notes"] = note

    problems = validate_metadata(metadata)
    if problems:
        result["status"] = "validation failed"
        result["problems"] = problems
        return result

    files_to_upload = _collect_files(bundle_dir, REPRO_DIR)

    if dry_run:
        result["status"] = "dry-run ok"
        result["file_count"] = len(files_to_upload)
        result["files"] = [name or fp.name for fp, name in files_to_upload]
        return result

    # Create or version deposition
    if new_version:
        if prev_dep_id is None:
            result["status"] = "error"
            result["error"] = "new_version=True but no previous deposition ID provided"
            return result
        status, body = new_version_deposition(base, token, prev_dep_id)
        if status not in (200, 201):
            result["status"] = "new-version failed"
            result["http_status"] = status
            result["error"] = body
            return result
        dep_id = body.get("id")
        bucket_url = body.get("links", {}).get("bucket")
        # Update metadata on the new version draft
        meta_status, meta_body = _request(
            "PUT",
            _auth_url(base, "/api/deposit/depositions/%d" % dep_id, token),
            data=json.dumps({"metadata": metadata}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        if meta_status not in (200, 201):
            result["status"] = "metadata update failed"
            result["http_status"] = meta_status
            result["error"] = meta_body
            return result
        body = meta_body
    else:
        status, body = create_deposition(base, token, metadata)
        if status not in (200, 201):
            result["status"] = "create failed"
            result["http_status"] = status
            result["error"] = body
            return result

        dep_id = body.get("id")
        bucket_url = body.get("links", {}).get("bucket")
    result["draft_id"] = dep_id
    result["bucket_url"] = bucket_url

    # Upload bookkeeping (defined here so stale-file deletion can record errors)
    uploaded = []
    upload_errors = []
    checksum_mismatches = []
    stale_warnings: list[str] = []

    # New versions are created as a copy of the previous deposition (files
    # included).  Uploads below only add/overwrite by name, so any file that
    # disappeared from the local bundle must be deleted explicitly, otherwise
    # it lingers in the new version.
    new_local_names = { (name or fp.name) for fp, name in files_to_upload }
    stale_deleted: list[str] = []
    if new_version:
        for f in list_deposition_files(base, token, dep_id):
            fname = f.get("filename")
            if not fname or fname in new_local_names:
                continue
            self_url = (f.get("links") or {}).get("self")
            if not self_url:
                continue
            ds, db = delete_deposition_file(base, token, self_url)
            if ds in (200, 204):
                stale_deleted.append(fname)
            else:
                stale_warnings.append(
                    "could not delete stale file %r (HTTP %s): %s"
                    % (fname, ds, db))
        result["stale_files_deleted"] = stale_deleted
        result["stale_delete_warnings"] = stale_warnings

    # Upload files (paper bundle first, then repro bundle)
    for filepath, upload_name in files_to_upload:
        if not bucket_url:
            upload_errors.append({"file": filepath.name, "status": 0,
                                  "error": "no bucket URL in deposition response"})
            continue
        local_md5 = compute_md5(filepath)
        s, b, server_md5 = upload_file(base, token, bucket_url, filepath,
                                       upload_name=upload_name)
        remote_name = upload_name or filepath.name
        if s not in (200, 201):
            upload_errors.append({"file": remote_name, "status": s, "error": b})
            continue
        if server_md5 is not None and server_md5 != local_md5:
            checksum_mismatches.append({
                "file": remote_name,
                "local_md5": local_md5,
                "server_md5": server_md5,
            })
            upload_errors.append({
                "file": remote_name, "status": s,
                "error": "MD5 mismatch: local=%s server=%s"
                        % (local_md5, server_md5)})
        else:
            uploaded.append(remote_name)

    result["uploaded"] = uploaded
    result["upload_errors"] = upload_errors
    result["checksum_mismatches"] = checksum_mismatches

    if upload_errors:
        result["status"] = "upload partially failed"
        return result

    # Delete if requested (test mode)
    if delete_after and not publish:
        del_status, del_body = delete_deposition(base, token, dep_id)
        result["delete_status"] = del_status
        if del_status in (200, 204):
            result["status"] = "ok (draft created, uploaded, and deleted)"
        else:
            result["status"] = "delete failed"
            result["delete_error"] = del_body
        return result

    # Publish if requested (single publish — mints one DOI)
    if publish:
        pub_status, pub_body = publish_deposition(base, token, dep_id)
        if pub_status in (200, 201, 202):
            result["status"] = "published"
            result["doi"] = pub_body.get("doi")
            result["concept_doi"] = pub_body.get("conceptdoi")
            result["record_url"] = pub_body.get("links", {}).get("html")
        else:
            result["status"] = "publish failed"
            result["publish_status"] = pub_status
            result["publish_error"] = pub_body
    else:
        result["status"] = "draft created (not published)"
        result["draft_url"] = body.get("links", {}).get("html")

    return result


def fetch_deposition(base: str, token: str, dep_id: int) -> tuple[int, dict | str]:
    """Fetch a single deposition (metadata + state) from Zenodo."""
    url = _auth_url(base, "/api/deposit/depositions/%d" % dep_id, token)
    return _request("GET", url)


def _metadata_value(field: str, value):
    """The comparable form of one metadata field's value."""
    if field == "license" and isinstance(value, str):
        # Zenodo stores the SPDX id lower-cased ('cc-by-4.0'); the committed
        # record writes it as the licence's own name ('CC-BY-4.0').
        return value.lower()
    if field in UNORDERED_METADATA and isinstance(value, list):
        return sorted(json.dumps(v, sort_keys=True) for v in value)
    return value


def compare_metadata(local: dict, live: dict) -> dict:
    """Compare a committed record's metadata with the live record's metadata.

    Every field of the committed file is compared, so an edit made through
    Zenodo's web interface -- a reworded title or description, a changed
    keyword, a dropped relation, an added field -- fails the audit even when no
    file in this repository changed.  Zenodo-assigned fields are excluded by
    name, as are fields the API does not return; both exclusions are reported,
    because a field that is silently skipped reads as a field that passed.
    """
    compared: list[str] = []
    mismatches: list[dict] = []
    not_compared: list[dict] = []
    for field in sorted(set(local) | set(live)):
        if field in SERVER_ASSIGNED_METADATA:
            not_compared.append({"field": field,
                                 "reason": "assigned by Zenodo"})
            continue
        if field in NOT_RETURNED_METADATA:
            not_compared.append({"field": field,
                                 "reason": NOT_RETURNED_METADATA[field]})
            continue
        compared.append(field)
        if field not in live:
            mismatches.append({"field": field, "committed": local[field],
                               "live": "<absent>"})
            continue
        if field not in local:
            mismatches.append({"field": field, "committed": "<absent>",
                               "live": live[field]})
            continue
        a = _metadata_value(field, local[field])
        b = _metadata_value(field, live[field])
        if a != b:
            mismatches.append({"field": field, "committed": local[field],
                               "live": live[field]})
    return {"fields_compared": compared, "mismatches": mismatches,
            "not_compared": not_compared}


def _related_equal(a: list[dict], b: list[dict]) -> bool:
    def norm(r):
        return (r.get("scheme"), r.get("identifier"), r.get("relation"))
    return sorted(norm(r) for r in a) == sorted(norm(r) for r in b)


def verify_paper(base: str, token: str, paper_id: str, dep_id: int) -> dict:
    """Audit one published paper deposition against the local bundle."""
    info = PAPERS[paper_id]
    result: dict = {"paper": paper_id, "deposition_id": dep_id,
                    "checks": {}}
    expected_version_doi = "10.5281/zenodo.%d" % dep_id

    status, body = fetch_deposition(base, token, dep_id)
    result["checks"]["deposition_resolves"] = (status == 200)
    if status != 200:
        result["status"] = "FAIL"
        result["error"] = body
        return result

    assert isinstance(body, dict)
    result["doi"] = body.get("doi")
    result["conceptdoi"] = body.get("conceptdoi")
    result["state"] = body.get("state")
    result["checks"]["doi_matches"] = (body.get("doi") == expected_version_doi)
    result["checks"]["has_concept_doi"] = bool(body.get("conceptdoi"))
    result["checks"]["published"] = (
        body.get("doi") is not None
        and body.get("state") not in ("inprogress", "unsubmitted", None))

    meta = body.get("metadata") or {}
    local_meta = json.loads(info["metadata"].read_text(encoding="utf-8"))
    expected_ver = local_meta.get("version")
    actual_ver = meta.get("version")
    result["actual_version"] = actual_ver
    if expected_ver:
        result["checks"]["version_field"] = (actual_ver == expected_ver)
    else:
        result["checks"]["version_field"] = (actual_ver is not None)

    notes = meta.get("notes") or ""
    result["checks"]["notes_has_commit"] = ("Source commit:" in str(notes))

    # The whole committed metadata record, not only its version: a record can be
    # edited in Zenodo's web interface without a commit here, so the audit has to
    # compare what the live record says with what this repository says it says.
    result["metadata_file"] = info["metadata"].relative_to(REPO).as_posix()
    comparison = compare_metadata(local_meta, meta)
    result["metadata_fields_compared"] = comparison["fields_compared"]
    result["metadata_mismatches"] = comparison["mismatches"]
    result["metadata_not_compared"] = comparison["not_compared"]
    result["checks"]["metadata_matches_local"] = not comparison["mismatches"]

    # File checksum audit.  The bundles live under zenodo-upload/, which is
    # gitignored and built by zenodo_upload.py: a clean checkout holds the
    # records but not the files.  That is a precondition, not a failure, so the
    # file half is reported as not checked and excluded from the verdict, while
    # everything read from the live record still decides it.  An absent bundle
    # must never read as "nothing expected", which would pass the file check.
    bundle_dir = info["bundle"]
    result["files_checked"] = bundle_dir.is_dir()
    if result["files_checked"]:
        local_files = _collect_files(bundle_dir, REPRO_DIR)
        expected: dict[str, str] = {}
        for fp, name in local_files:
            expected[name or fp.name] = compute_md5(fp)

        remote_files = list_deposition_files(base, token, dep_id)
        remote_map: dict[str, str | None] = {}
        for f in remote_files:
            c = f.get("checksum")
            if isinstance(c, str):
                c = c.removeprefix("md5:")
            remote_map[f.get("filename")] = c

        missing = [n for n in expected if n not in remote_map]
        mismatched = []
        for n, md5 in expected.items():
            if n in BUILD_STAMPED_FILES:
                continue
            if n in remote_map and remote_map[n] is not None \
                    and remote_map[n] != md5:
                mismatched.append({"file": n, "local": md5,
                                   "remote": remote_map[n]})
        extra = [n for n in remote_map if n not in expected]

        result["checks"]["all_files_present"] = (len(missing) == 0)
        result["checks"]["checksums_match"] = (len(mismatched) == 0)
        result["missing_files"] = missing
        result["mismatched_checksums"] = mismatched
        result["extra_files"] = extra
        result["files_not_compared"] = [
            n for n in BUILD_STAMPED_FILES if n in expected and n in remote_map]
        result["file_count_expected"] = len(expected)
        result["file_count_remote"] = len(remote_map)
    else:
        try:
            where = bundle_dir.relative_to(REPO).as_posix()
        except ValueError:
            where = str(bundle_dir)
        result["files_not_checked_because"] = (
            "%s is absent (gitignored; build it with "
            "python -m benchmarks.zenodo_upload)" % where)
        result["missing_files"] = []
        result["mismatched_checksums"] = []
        result["extra_files"] = []
        result["file_count_expected"] = None
        result["file_count_remote"] = None

    # Core (hard) checks: everything except the advisory metadata-injection
    # checks, which only apply to records published after that feature landed.
    advisory = {"version_field", "notes_has_commit"}
    hard_checks = {k: v for k, v in result["checks"].items()
                   if k not in advisory}
    result["status"] = "PASS" if all(hard_checks.values()) else "FAIL"
    return result


def verify_software(base: str, token: str, paper_concept_dois: list[str]) -> dict:
    """Audit the software record's isDocumentedBy links."""
    software_doi = "10.5281/zenodo.24815247"
    result: dict = {"record": "software", "doi": software_doi, "checks": {}}
    result["doi"] = software_doi
    sid = int(software_doi.rsplit(".", 1)[-1])

    status, body = fetch_deposition(base, token, sid)
    result["checks"]["deposition_resolves"] = (status == 200)
    if status != 200:
        result["status"] = "FAIL"
        result["error"] = body
        return result
    assert isinstance(body, dict)
    result["state"] = body.get("state")
    result["checks"]["published"] = (body.get("doi") is not None
                                     and body.get("state") not in
                                     ("inprogress", "unsubmitted", None))
    meta = body.get("metadata") or {}
    current_related = meta.get("related_identifiers") or []

    # Build desired related identifiers (github isPartOf + isDocumentedBy)
    desired = [{"scheme": "url", "identifier":
                "https://github.com/nueraresearch/project-organica",
                "relation": "isPartOf", "resource_type": "software"}]
    for cd in paper_concept_dois:
        desired.append({"scheme": "doi", "identifier": cd,
                        "relation": "isDocumentedBy"})

    result["checks"]["isDocumentedBy_match"] = _related_equal(current_related,
                                                              desired)
    result["current_related"] = current_related
    result["desired_related"] = desired
    result["status"] = "PASS" if all(result["checks"].values()) else "FAIL"
    return result


def verify_supersession(base: str, token: str,
                        paper_ids: list[str]) -> list[dict]:
    """Audit the declared v1.0.0 -> v1.0.1 supersession pairs."""
    results: list[dict] = []
    for pid in paper_ids:
        pair = SUPERSEDED.get(pid)
        if pair is None:
            results.append({"paper": pid, "status": "FAIL", "checks": {},
                            "error": "no declared pair"})
            continue
        old_id, new_id = pair["superseded"], pair["canonical"]
        checks: dict = {}
        entry: dict = {"paper": pid, "superseded": _record_doi(old_id),
                       "canonical": _record_doi(new_id), "checks": checks}
        old_status, old = fetch_deposition(base, token, old_id)
        new_status, new = fetch_deposition(base, token, new_id)
        checks["both_records_resolve"] = (old_status == 200
                                         and new_status == 200)
        if not checks["both_records_resolve"]:
            entry["status"] = "FAIL"
            entry["error"] = {"superseded_http": old_status,
                              "canonical_http": new_status}
            results.append(entry)
            continue
        assert isinstance(old, dict) and isinstance(new, dict)
        old_meta = old.get("metadata") or {}
        new_meta = new.get("metadata") or {}
        checks["superseded_version_label"] = old_meta.get("version") == "v1.0.0"
        checks["canonical_version_label"] = new_meta.get("version") == "v1.0.1"
        checks["superseded_isObsoletedBy_canonical"] = _has_relation(
            old_meta, "isObsoletedBy", _record_doi(new_id))
        checks["canonical_obsoletes_superseded"] = _has_relation(
            new_meta, "obsoletes", _record_doi(old_id))
        entry["status"] = "PASS" if all(checks.values()) else "FAIL"
        results.append(entry)
    return results


def _short(value, limit: int = 160) -> str:
    """One line of a metadata value, for the audit's terminal output."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= limit else text[:limit - 3] + "..."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--environment", choices=["sandbox", "production"],
                        default="sandbox",
                        help="target environment (default: sandbox)")
    parser.add_argument("--publish", action="store_true",
                        help="publish depositions (IRREVERSIBLE in production)")
    parser.add_argument("--dry-run", action="store_true",
                        help="validate metadata and list files; no network calls")
    parser.add_argument("--papers", default="01,02,07",
                        help="comma-separated paper IDs (default: 01,02,07)")
    parser.add_argument("--token", default=None,
                        help="access token (default: from environment)")
    parser.add_argument("--delete-after", action="store_true",
                        help="delete drafts after upload (test mode, no publish)")
    parser.add_argument("--new-version", action="store_true",
                        help="create a new version of the latest deposition "
                             "(uses Zenodo newversion API, shares concept DOI)")
    parser.add_argument("--force-new", action="store_true",
                        help="force creation of a fresh deposition even if a "
                             "latest deposition ID exists")
    parser.add_argument("--prev-deposition", type=int, default=None,
                        help="previous deposition ID for --new-version "
                             "(overrides stored value)")
    parser.add_argument("--version", default=None,
                        help="version string to record in deposition metadata "
                             "(default: value in the metadata file, or auto)")
    parser.add_argument("--sync-software-record", action="store_true",
                        help="after publishing papers, update the software "
                             "record's isDocumentedBy links to the new concept DOIs")
    parser.add_argument("--propagate-dois", action="store_true",
                        help="after publishing papers, propagate the new paper "
                             "DOIs into papers/README.md, CITATION.cff, "
                             "CHANGELOG.md and docs/USER-MANUAL.md "
                             "(preview; combine with --apply via the standalone "
                             "module to write)")
    parser.add_argument("--verify", action="store_true",
                        help="audit live Zenodo records: published DOIs, file "
                             "checksums, metadata against the committed "
                             "zenodo/*.json, and software-record "
                             "isDocumentedBy links (no mutations)")
    args = parser.parse_args(argv)

    env_config = ENVIRONMENTS[args.environment]
    base_url = env_config["base_url"]
    token_env = env_config["token_env"]
    token = args.token or _token(token_env)

    paper_ids = [p.strip() for p in args.papers.split(",")]

    # Validate paper IDs
    for pid in paper_ids:
        if pid not in PAPERS:
            print("unknown paper ID: %s (valid: %s)" % (pid, ", ".join(PAPERS)))
            return 1

    # Load latest deposition IDs
    latest_depositions = load_latest_depositions()

    # Resolve the source commit SHA once for this run.
    commit_sha = get_git_commit()

    # Check token
    if not args.dry_run and not token:
        print("blocked: set %s (or pass --token)" % token_env)
        return 2

    # --verify: audit live records, no mutations.
    if args.verify:
        if not token:
            print("blocked: set %s (or pass --token)" % token_env)
            return 2
        latest = load_latest_depositions()
        print("\n=== VERIFY: paper depositions ===")
        verify_results = []
        paper_concept_dois: list[str] = []
        for pid in paper_ids:
            if pid not in latest:
                print("  Paper %s: NO TRACKED DEPOSITION (run a publish first)" % pid)
                verify_results.append({"paper": pid, "status": "FAIL",
                                      "error": "no tracked deposition"})
                continue
            dep_id = latest[pid]
            vr = verify_paper(base_url, token, pid, dep_id)
            verify_results.append(vr)
            if vr.get("conceptdoi"):
                paper_concept_dois.append(vr["conceptdoi"])
            print("  Paper %s (dep %s): %s" % (pid, dep_id, vr.get("status")))
            advisory = {"version_field", "notes_has_commit"}
            for k, v in vr.get("checks", {}).items():
                tag = "OK" if v else ("FAIL" if k not in advisory else "advisory")
                print("      %-22s %s" % (k, tag))
            print("      metadata               %d field(s) compared with %s%s"
                  % (len(vr.get("metadata_fields_compared") or []),
                     vr.get("metadata_file", "the committed record"),
                     "" if vr.get("checks", {}).get("metadata_matches_local")
                     else " — DIFFERS"))
            for m in vr.get("metadata_mismatches") or []:
                print("      METADATA MISMATCH %s: committed=%s live=%s"
                      % (m["field"], _short(m["committed"]),
                         _short(m["live"])))
            for n in vr.get("metadata_not_compared") or []:
                print("      metadata not compared  %s (%s)"
                      % (n["field"], n["reason"]))
            if vr.get("missing_files"):
                print("      missing: %s" % ", ".join(vr["missing_files"]))
            if vr.get("mismatched_checksums"):
                for m in vr["mismatched_checksums"]:
                    print("      MISMATCH %s: local=%s remote=%s" %
                          (m["file"], m["local"], m["remote"]))
            if vr.get("extra_files"):
                print("      extra: %s" % ", ".join(vr["extra_files"]))
            if vr.get("files_not_compared"):
                print("      not compared           %s (written at build time: date, "
                      "platform, Python and toolchain paths)"
                      % ", ".join(vr["files_not_compared"]))
            if vr.get("files_checked") is False:
                print("      files                  NOT CHECKED: %s"
                      % vr.get("files_not_checked_because"))

        print("\n=== VERIFY: supersession links (v1.0.0 -> v1.0.1) ===")
        supersession = verify_supersession(base_url, token, paper_ids)
        for sr in supersession:
            print("  Paper %s: %s" % (sr["paper"], sr.get("status")))
            for k, v in sr.get("checks", {}).items():
                print("      %-34s %s" % (k, "OK" if v else "FAIL"))
            if sr.get("error"):
                print("      error: %s" % sr["error"])

        print("\n=== VERIFY: software record ===")
        if paper_concept_dois:
            sw = verify_software(base_url, token, paper_concept_dois)
        else:
            sw = {"status": "FAIL", "error": "no paper concept DOIs to check"}
        print("  Software record: %s" % sw.get("status"))
        for k, v in sw.get("checks", {}).items():
            print("      %-22s %s" % (k, "OK" if v else "FAIL"))
        if sw.get("current_related") is not None:
            print("  current related_identifiers:")
            for r in sw.get("current_related", []):
                print("      %s" % r)
            print("  desired related_identifiers:")
            for r in sw.get("desired_related", []):
                print("      %s" % r)

        unchecked = [v for v in verify_results
                     if v.get("files_checked") is False]
        if unchecked:
            print("\nNOTE: the file checksums of %d paper record(s) were not "
                  "audited: zenodo-upload/ is gitignored and absent. Every other "
                  "check above ran, and a supersession failure still fails this "
                  "audit." % len(unchecked))

        all_pass = (all(v.get("status") == "PASS" for v in verify_results)
                    and all(s.get("status") == "PASS" for s in supersession)
                    and sw.get("status") == "PASS")
        print("\n" + "=" * 60)
        print("VERIFY: %s" % ("ALL CHECKS PASSED" if all_pass else "FAILURES FOUND"))
        print("=" * 60)

        # Write results
        out_path = REPO / ".scratch" / "zenodo_verify_results.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps({"papers": verify_results, "software": sw,
                        "supersession": supersession}, indent=2,
                       default=str), encoding="utf-8")
        print("results written to %s" % out_path)
        return 0 if all_pass else 1

    # Safety: production + publish requires confirmation
    if args.environment == "production" and args.publish and not args.dry_run:
        print("WARNING: about to PUBLISH %d paper(s) to PRODUCTION Zenodo." %
              len(paper_ids))
        print("This mints PERMANENT DOIs that cannot be deleted.")
        print("Papers: %s" % ", ".join(paper_ids))
        try:
            answer = input("Type 'PUBLISH' to confirm: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\naborted")
            return 1
        if answer != "PUBLISH":
            print("aborted (confirmation not received)")
            return 1

    results = []
    for pid in paper_ids:
        print("\n=== %s ===" % PAPERS[pid]["name"])

        # Determine whether to create a new version
        use_new_version = args.new_version and not args.force_new
        prev_dep = None
        if use_new_version:
            if args.prev_deposition is not None:
                prev_dep = args.prev_deposition
            elif pid in latest_depositions:
                prev_dep = latest_depositions[pid]
            else:
                print("  no previous deposition ID found for paper %s; "
                      "falling back to fresh creation" % pid)
                use_new_version = False

        result = deposit_paper(base_url, token, pid,
                               publish=args.publish, dry_run=args.dry_run,
                               delete_after=args.delete_after,
                               new_version=use_new_version,
                               prev_dep_id=prev_dep,
                               version=args.version,
                               commit_sha=commit_sha)
        results.append(result)

        for w in result.get("stale_delete_warnings", []) or []:
            print("  WARNING: %s" % w)

        # Track latest deposition ID ONLY after a successful publication.
        # A deleted draft (--delete-after) or a failed publication must not
        # overwrite the tracker: otherwise the next --new-version run would
        # point at a deleted/unpublished deposition and fail.
        if result.get("status") == "published" and result.get("draft_id"):
            latest_depositions[pid] = result["draft_id"]
            # Record the concept DOI alongside the deposition ID so that
            # downstream tools (sync, propagation) can work offline.
            cd = result.get("concept_doi")
            if cd:
                latest_depositions.setdefault("concept_dois", {})[pid] = cd
            save_latest_depositions(latest_depositions)

        if result.get("status") == "validation failed":
            print("  VALIDATION FAILED: %s" % "; ".join(result["problems"]))
        elif result.get("status") == "dry-run ok":
            print("  dry-run ok: %d files" % result["file_count"])
            for f in result["files"]:
                print("    - %s" % f)
        elif result.get("status") == "new-version failed":
            print("  NEW-VERSION FAILED (HTTP %s): %s" %
                  (result.get("http_status"), result.get("error")))
        elif result.get("status") == "create failed":
            print("  CREATE FAILED (HTTP %s): %s" %
                  (result.get("http_status"), result.get("error")))
        elif result.get("status") == "upload partially failed":
            print("  uploaded %d files, %d errors" %
                  (len(result["uploaded"]), len(result["upload_errors"])))
            for e in result["upload_errors"]:
                print("    ERROR %s: HTTP %s" % (e["file"], e["status"]))
        elif result.get("status") == "published":
            print("  PUBLISHED — DOI: %s" % result.get("doi"))
            print("  record: %s" % result.get("record_url"))
            print("  uploaded %d files (paper + repro bundle)" %
                  len(result.get("uploaded", [])))
        elif result.get("status") == "draft created (not published)":
            print("  draft created (not published)")
            print("  draft ID: %s" % result.get("draft_id"))
            print("  draft URL: %s" % result.get("draft_url"))
            print("  uploaded %d files (paper + repro bundle)" %
                  len(result.get("uploaded", [])))
        else:
            print("  %s" % result.get("status"))

    # Optionally synchronize the software record's isDocumentedBy links.
    if args.sync_software_record and args.publish:
        print("\n=== syncing software record isDocumentedBy links ===")
        try:
            sys.path.insert(0, str(REPO / "benchmarks"))
            import sync_software_record as ssr
            latest = load_latest_depositions()
            concept_dois = []
            for pid, dep_id in sorted(latest.items()):
                cd = ssr.concept_doi_for_version(
                    "10.5281/zenodo.%s" % dep_id, token=token)
                concept_dois.append(cd)
            res = ssr.sync(concept_dois, token, publish=args.publish)
            print(json.dumps(res, indent=2))
        except Exception as exc:
            print("software record sync failed: %s" % exc)

    # Optionally propagate the new paper DOIs into the documentation.
    if args.propagate_dois and args.publish:
        print("\n=== propagating paper DOIs into documentation ===")
        try:
            sys.path.insert(0, str(REPO / "benchmarks"))
            import propagate_dois as pd
            import io
            import contextlib
            buf = io.StringIO()
            argv = ["--environment", args.environment, "--apply"]
            with contextlib.redirect_stdout(buf):
                rc = pd.main(argv)
            print(buf.getvalue())
        except Exception as exc:
            print("DOI propagation failed: %s" % exc)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for r in results:
        status = r.get("status", "unknown")
        doi = r.get("doi", "")
        draft_id = r.get("draft_id", "")
        extra = ""
        if doi:
            extra = " DOI=%s" % doi
        elif draft_id:
            extra = " draft=%s" % draft_id
        print("  Paper %s: %s%s" % (r["paper"], status, extra))

    # Write results to a JSON file for record-keeping
    out_path = REPO / ".scratch" / "zenodo_deposit_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2, default=str),
                        encoding="utf-8")
    print("\nresults written to %s" % out_path)

    failed = any(r.get("status") in ("validation failed", "create failed",
                                     "upload partially failed", "publish failed")
                 for r in results)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

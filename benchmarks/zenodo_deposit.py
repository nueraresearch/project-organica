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

    When --publish is used, the script also attaches the reproduction bundle
    (REPRODUCE.md, ENVIRONMENT.json, PDFs, SHA256SUMS from
    zenodo-upload/05-reproduction/) to each paper AFTER the DOI is minted,
    by unlocking the published record via the edit action, uploading the
    files, and publishing the edit.  The DOI from the initial publish is
    the one recorded; the edit publishes a new version with the same
    concept DOI.

Environment:
    ZENODO_SANDBOX_TOKEN  — for --environment sandbox
    ZENODO_TOKEN          — for --environment production

A production deposit mints a permanent DOI and cannot be deleted by the
depositor.  The script defaults to sandbox and requires --publish to
actually publish, so a bare run never mints a DOI.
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


def compute_md5(filepath: Path) -> str:
    """Compute the MD5 hex digest of a file."""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def upload_file(base: str, token: str, bucket_url: str,
                filepath: Path) -> tuple[int, dict, str | None]:
    """Upload a single file via the bucket URL.

    Returns (http_status, response_body, server_checksum).
    server_checksum is the MD5 reported by Zenodo (without the 'md5:' prefix),
    or None if the response did not include one.
    """
    url = bucket_url + "/" + urllib.parse.quote(filepath.name, safe="") + \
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


def edit_deposition(base: str, token: str, dep_id: int) -> tuple[int, dict]:
    """Unlock a published deposition for editing (creates an editable draft)."""
    url = _auth_url(base, "/api/deposit/depositions/%d/actions/edit" % dep_id,
                    token)
    return _request("POST", url)


def delete_deposition(base: str, token: str, dep_id: int) -> tuple[int, dict]:
    """Delete a deposition (only works for unpublished drafts)."""
    url = _auth_url(base, "/api/deposit/depositions/%d" % dep_id, token)
    return _request("DELETE", url)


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


def deposit_paper(base: str, token: str, paper_id: str,
                  publish: bool = False, dry_run: bool = False,
                  delete_after: bool = False) -> dict:
    """Create, populate and optionally publish one paper deposition."""
    info = PAPERS[paper_id]
    bundle_dir = info["bundle"]
    meta_path = info["metadata"]

    result: dict = {"paper": paper_id, "name": info["name"]}

    # Load metadata
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    problems = validate_metadata(metadata)
    if problems:
        result["status"] = "validation failed"
        result["problems"] = problems
        return result

    if dry_run:
        files = sorted(f for f in bundle_dir.iterdir() if f.is_file())
        result["status"] = "dry-run ok"
        result["file_count"] = len(files)
        result["files"] = [f.name for f in files]
        return result

    # Create deposition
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

    # Upload files
    files = sorted(f for f in bundle_dir.iterdir() if f.is_file())
    uploaded = []
    upload_errors = []
    checksum_mismatches = []
    for filepath in files:
        if not bucket_url:
            upload_errors.append({"file": filepath.name, "status": 0,
                                  "error": "no bucket URL in deposition response"})
            continue
        local_md5 = compute_md5(filepath)
        s, b, server_md5 = upload_file(base, token, bucket_url, filepath)
        if s not in (200, 201):
            upload_errors.append({"file": filepath.name, "status": s, "error": b})
            continue
        if server_md5 is not None and server_md5 != local_md5:
            checksum_mismatches.append({
                "file": filepath.name,
                "local_md5": local_md5,
                "server_md5": server_md5,
            })
            upload_errors.append({
                "file": filepath.name, "status": s,
                "error": "MD5 mismatch: local=%s server=%s"
                        % (local_md5, server_md5)})
        else:
            uploaded.append(filepath.name)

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

    # Publish if requested (mints the DOI)
    if publish:
        pub_status, pub_body = publish_deposition(base, token, dep_id)
        if pub_status not in (200, 201, 202):
            result["status"] = "publish failed"
            result["publish_status"] = pub_status
            result["publish_error"] = pub_body
            return result

        result["status"] = "published"
        result["doi"] = pub_body.get("doi")
        result["concept_doi"] = pub_body.get("conceptdoi")
        result["record_url"] = pub_body.get("links", {}).get("html")

        # Attach reproduction files (step 5) AFTER the DOI is minted.
        # This uses the edit action to unlock the published record,
        # uploads the reproduction bundle, then publishes the edit.
        if REPRO_DIR.is_dir():
            repro_files = sorted(f for f in REPRO_DIR.iterdir() if f.is_file())
            if repro_files:
                edit_status, edit_body = edit_deposition(base, token, dep_id)
                if edit_status in (200, 201):
                    edit_dep_id = edit_body.get("id", dep_id)
                    edit_bucket = edit_body.get("links", {}).get("bucket")
                    repro_uploaded = []
                    repro_errors = []
                    for filepath in repro_files:
                        if not edit_bucket:
                            repro_errors.append({
                                "file": filepath.name, "status": 0,
                                "error": "no bucket URL in edit response"})
                            continue
                        local_md5 = compute_md5(filepath)
                        s, b, server_md5 = upload_file(
                            base, token, edit_bucket, filepath)
                        if s not in (200, 201):
                            repro_errors.append({
                                "file": filepath.name, "status": s, "error": b})
                            continue
                        if server_md5 is not None and server_md5 != local_md5:
                            repro_errors.append({
                                "file": filepath.name, "status": s,
                                "error": "MD5 mismatch: local=%s server=%s"
                                        % (local_md5, server_md5)})
                        else:
                            repro_uploaded.append(filepath.name)
                    result["repro_uploaded"] = repro_uploaded
                    result["repro_errors"] = repro_errors

                    if repro_errors:
                        result["repro_status"] = "upload partially failed"
                    else:
                        # Publish the edit (creates a new version with repro files)
                        edit_pub_status, edit_pub_body = publish_deposition(
                            base, token, edit_dep_id)
                        if edit_pub_status in (200, 201, 202):
                            result["repro_status"] = "published"
                            result["repro_doi"] = edit_pub_body.get("doi")
                            result["repro_record_url"] = edit_pub_body.get(
                                "links", {}).get("html")
                        else:
                            result["repro_status"] = "publish failed"
                            result["repro_publish_status"] = edit_pub_status
                            result["repro_publish_error"] = edit_pub_body
                else:
                    result["repro_status"] = "edit unlock failed"
                    result["repro_edit_status"] = edit_status
                    result["repro_edit_error"] = edit_body
    else:
        result["status"] = "draft created (not published)"
        result["draft_url"] = body.get("links", {}).get("html")

    return result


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

    # Check token
    if not args.dry_run and not token:
        print("blocked: set %s (or pass --token)" % token_env)
        return 2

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
        result = deposit_paper(base_url, token, pid,
                               publish=args.publish, dry_run=args.dry_run,
                               delete_after=args.delete_after)
        results.append(result)

        if result.get("status") == "validation failed":
            print("  VALIDATION FAILED: %s" % "; ".join(result["problems"]))
        elif result.get("status") == "dry-run ok":
            print("  dry-run ok: %d files" % result["file_count"])
            for f in result["files"]:
                print("    - %s" % f)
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
            repro_status = result.get("repro_status")
            if repro_status:
                print("  repro files: %s" % repro_status)
                if repro_status == "published":
                    print("    repro DOI: %s" % result.get("repro_doi"))
                elif repro_status in ("upload partially failed",
                                     "publish failed", "edit unlock failed"):
                    print("    uploaded %d, errors %d" %
                          (len(result.get("repro_uploaded", [])),
                           len(result.get("repro_errors", []))))
        elif result.get("status") == "draft created (not published)":
            print("  draft created (not published)")
            print("  draft ID: %s" % result.get("draft_id"))
            print("  draft URL: %s" % result.get("draft_url"))
            print("  uploaded %d files" % len(result.get("uploaded", [])))
        else:
            print("  %s" % result.get("status"))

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

"""Create, validate and discard a draft Zenodo record for every ``zenodo/*.json``
payload, against the *sandbox* API, so a metadata or schema error is caught
before anyone touches a production record.

    python -m benchmarks.zenodo_sandbox_dryrun            # needs ZENODO_SANDBOX_TOKEN
    python -m benchmarks.zenodo_sandbox_dryrun --validate-only

A production deposit mints a permanent DOI and cannot be deleted by the
depositor, so the only safe place to rehearse it is the sandbox.  The token is
read from the ``ZENODO_SANDBOX_TOKEN`` environment variable (or ``--token``);
it is never written to disk or printed.  When no token is present the module
reports ``blocked`` and exits 2 instead of pretending to have run.

Every draft it creates is deleted before the module returns, even on failure,
so the sandbox account is left empty.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
METADATA_DIR = REPO / "zenodo"
BASE_URL = "https://sandbox.zenodo.org/api/deposit/depositions"

#: Fields every Zenodo deposition metadata needs before the form accepts it.
REQUIRED_FIELDS = ("upload_type", "title", "creators", "description",
                   "access_right", "license")


def _token(args) -> str | None:
    if getattr(args, "token", None):
        return args.token
    return os.environ.get("ZENODO_SANDBOX_TOKEN")


def _payloads(directory: Path = METADATA_DIR) -> list[Path]:
    return sorted(directory.glob("*.json"))


def validate_payload(payload: dict) -> list[str]:
    """Structural checks that do not need the network."""
    problems: list[str] = []
    meta = payload.get("metadata", payload)
    for field in REQUIRED_FIELDS:
        if not meta.get(field):
            problems.append("missing required field: %s" % field)
    creators = meta.get("creators") or []
    if creators:
        for index, creator in enumerate(creators):
            if not creator.get("name"):
                problems.append("creator %d has no name" % index)
    if meta.get("description") and len(str(meta["description"])) < 3:
        problems.append("description is too short to be useful")
    return problems


def _request(method: str, url: str, data: bytes | None = None,
             headers: dict | None = None) -> tuple[int, dict]:
    request = urllib.request.Request(url, data=data, method=method,
                                    headers=headers or {})
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read().decode("utf-8", "replace")
            return response.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"message": body}
        return exc.code, parsed


def create_draft(payload: dict, token: str) -> tuple[int, dict]:
    meta = payload.get("metadata", payload)
    body = json.dumps({"metadata": meta}).encode("utf-8")
    url = "%s?access_token=%s" % (BASE_URL, urllib.parse.quote(token, safe=""))
    return _request("POST", url, data=body)


def delete_draft(dep_id, token: str) -> tuple[int, dict]:
    url = "%s/%s?access_token=%s" % (BASE_URL, dep_id,
                                     urllib.parse.quote(token, safe=""))
    return _request("DELETE", url)


def run(directory: Path = METADATA_DIR, token: str | None = None,
       validate_only: bool = False) -> list[dict]:
    results: list[dict] = []
    for path in _payloads(directory):
        payload = json.loads(path.read_text(encoding="utf-8"))
        entry: dict = {"file": path.name, "problems": validate_payload(payload)}
        if entry["problems"]:
            results.append(entry)
            continue
        if validate_only:
            entry["status"] = "validated"
            results.append(entry)
            continue
        if not token:
            entry["status"] = "blocked (no token)"
            results.append(entry)
            continue
        status, body = create_draft(payload, token)
        entry["create_status"] = status
        if status not in (200, 201):
            entry["status"] = "create failed"
            entry["error"] = body
            results.append(entry)
            continue
        dep_id = body.get("id")
        entry["draft_id"] = dep_id
        # Always discard, even if a later step fails.
        try:
            del_status, _ = delete_draft(dep_id, token)
            entry["delete_status"] = del_status
            entry["status"] = "ok (draft created and discarded)"
        except Exception as exc:  # pragma: no cover - defensive
            entry["status"] = "delete failed: %s" % exc
        results.append(entry)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-only", action="store_true",
                        help="structural checks only; no network calls")
    parser.add_argument("--token", default=None,
                        help="Zenodo sandbox token (default: $ZENODO_SANDBOX_TOKEN)")
    parser.add_argument("--directory", default=None,
                        help="metadata directory (default: zenodo/)")
    args = parser.parse_args(argv)

    directory = Path(args.directory).expanduser() if args.directory else METADATA_DIR
    token = _token(args)
    results = run(directory=directory, token=token,
                  validate_only=args.validate_only)

    blocked = False
    failed = False
    for entry in results:
        print("%-32s %s" % (entry["file"], entry.get("status",
              "problems: " + "; ".join(entry["problems"]))))
        if entry.get("problems"):
            failed = True
        if entry.get("status", "").startswith("blocked"):
            blocked = True
        if entry.get("create_status") not in (None, 200, 201) and "create_status" in entry:
            failed = True

    if failed:
        return 1
    if blocked and not args.validate_only:
        print("blocked: set ZENODO_SANDBOX_TOKEN (or pass --token) to run the "
              "sandbox dry-run")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

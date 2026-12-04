"""Synchronize the software record's ``isDocumentedBy`` links with the latest
paper concept DOIs.

    python -m benchmarks.sync_software_record             # plan only (no mutation)
    python -m benchmarks.sync_software_record --publish   # apply (edit + publish)

The script reads ``zenodo/latest_depositions.json`` for the latest published
version deposition ID per paper, fetches each record from Zenodo to obtain its
concept DOI, then edits the software record (``10.5281/zenodo.24815247``) so
its ``related_identifiers`` contain:

    * the existing ``isPartOf`` GitHub URL entry
    * one ``isDocumentedBy`` entry per paper concept DOI

and publishes the record (minting a new software version).  Idempotent: if the
links already match, no edit/publish happens.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import zenodo_deposit as zd  # noqa: E402

SOFTWARE_VERSION_DOI = "10.5281/zenodo.24815247"
GITHUB_URL = "https://github.com/nueraresearch/project-organica"


def _token(env_name: str) -> str | None:
    return os.environ.get(env_name)


def fetch_record(doi: str, token: str | None = None) -> dict:
    rid = zd.record_id_from_doi(doi) if hasattr(zd, "record_id_from_doi") else doi.rsplit(".", 1)[-1]
    # zenodo_resolve has record_id_from_doi; reuse if available
    try:
        import zenodo_resolve as zr
        rid = zr.record_id_from_doi(doi)
    except Exception:
        rid = doi.rsplit(".", 1)[-1]
    url = "https://zenodo.org/api/records/%s" % rid
    if token:
        url += "?access_token=" + urllib.parse.quote(token, safe="")
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def concept_doi_for_version(version_doi: str, token: str | None = None) -> str:
    rec = fetch_record(version_doi, token=token)
    cd = rec.get("conceptdoi") or rec.get("conceptDOI")
    if not cd:
        # fall back: conceptrecid
        crid = rec.get("conceptrecid")
        if crid:
            cd = "10.5281/zenodo.%s" % crid
    if not cd:
        raise RuntimeError("no concept DOI for %s" % version_doi)
    return cd


def current_software_related(token: str | None) -> list[dict]:
    rec = fetch_record(SOFTWARE_VERSION_DOI, token=token)
    meta = rec.get("metadata", rec)
    rel = meta.get("related_identifiers") or []
    return list(rel)


def build_related(concept_dois: list[str]) -> list[dict]:
    related = [{"scheme": "url", "identifier": GITHUB_URL,
                "relation": "isPartOf", "resource_type": "software"}]
    for cd in concept_dois:
        related.append({"scheme": "doi", "identifier": cd,
                        "relation": "isDocumentedBy"})
    return related


def related_equal(a: list[dict], b: list[dict]) -> bool:
    def norm(r):
        return (r.get("scheme"), r.get("identifier"), r.get("relation"))
    return sorted(norm(r) for r in a) == sorted(norm(r) for r in b)


def sync(concept_dois: list[str], token: str, publish: bool = False) -> dict:
    result = {"concept_dois": concept_dois}
    current = current_software_related(token)
    desired = build_related(concept_dois)
    if related_equal(current, desired):
        result["status"] = "already in sync"
        return result
    result["current"] = current
    result["desired"] = desired
    if not publish:
        result["status"] = "planned (not applied) — pass --publish to apply"
        return result
    # Edit -> PUT metadata -> publish
    base = "https://zenodo.org"
    # software record id
    rid = SOFTWARE_VERSION_DOI.rsplit(".", 1)[-1]
    # POST actions/edit
    edit_url = base + "/api/deposit/depositions/%s/actions/edit?access_token=%s" % (
        rid, urllib.parse.quote(token, safe=""))
    req = urllib.request.Request(edit_url, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        dep = json.loads(r.read())
    dep_id = dep.get("id", rid)
    # PUT metadata
    put_url = base + "/api/deposit/depositions/%s?access_token=%s" % (
        dep_id, urllib.parse.quote(token, safe=""))
    payload = {"metadata": {"related_identifiers": desired}}
    # Preserve other metadata: fetch current deposition metadata
    meta = dep.get("metadata", {})
    meta["related_identifiers"] = desired
    payload = {"metadata": meta}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(put_url, data=data, method="PUT",
                                headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        dep = json.loads(r.read())
    # publish
    pub_url = base + "/api/deposit/depositions/%s/actions/publish?access_token=%s" % (
        dep_id, urllib.parse.quote(token, safe=""))
    req = urllib.request.Request(pub_url, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        pub = json.loads(r.read())
    result["status"] = "published"
    result["new_doi"] = pub.get("doi")
    result["record_url"] = pub.get("links", {}).get("html")
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", choices=["sandbox", "production"],
                        default="production")
    parser.add_argument("--publish", action="store_true",
                        help="apply the change (edit + publish); default is plan only")
    parser.add_argument("--token", default=None)
    args = parser.parse_args(argv)

    env_config = {"sandbox": ("https://sandbox.zenodo.org", "ZENODO_SANDBOX_TOKEN"),
                  "production": ("https://zenodo.org", "ZENODO_TOKEN")}[args.environment]
    token = args.token or os.environ.get(env_config[1])
    if not token:
        print("blocked: set %s" % env_config[1])
        return 2

    # Load latest deposition IDs
    latest_path = REPO / "zenodo" / "latest_depositions.json"
    if not latest_path.exists():
        print("no latest_depositions.json")
        return 1
    latest = json.loads(latest_path.read_text(encoding="utf-8"))

    concept_dois = []
    for pid, dep_id in sorted(latest.items()):
        version_doi = "10.5281/zenodo.%s" % dep_id
        cd = concept_doi_for_version(version_doi, token=token)
        concept_dois.append(cd)
        print("Paper %s: version %s -> concept %s" % (pid, version_doi, cd))

    result = sync(concept_dois, token, publish=args.publish)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status") in ("already in sync", "published",
                                         "dry-run (no changes)") else 1


if __name__ == "__main__":
    sys.exit(main())
PYEOF
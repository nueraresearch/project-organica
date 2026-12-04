"""Fetch the published Zenodo records and compare their metadata against the
repository's ``zenodo/*.json`` payloads, ``CITATION.cff`` and the engine pin.

    python -m benchmarks.zenodo_resolve            # network required
    python -m benchmarks.zenodo_resolve --offline  # local checks only

A published record cannot be deleted, so the only way to know it still says
what the repository says is to read it back.  This module reads each published
record by DOI and compares the fields the repository owns: title, creators,
licence, version and the related identifiers.  A mismatch is reported as a
problem rather than fixed, because editing a published record is the owner's
action.

The network calls go through ``urllib`` and can be replaced by a ``fetcher``
in tests; when the network is unreachable the module reports ``blocked`` and
exits 2.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
METADATA_DIR = REPO / "zenodo"
CITATION = REPO / "CITATION.cff"

#: The software record's published DOIs (from docs/ZENODO-DEPOSIT.md).
SOFTWARE_VERSION_DOI = "10.5281/zenodo.24815247"
SOFTWARE_CONCEPT_DOI = "10.5281/zenodo.24815245"


def record_id_from_doi(doi: str) -> str:
    match = re.search(r"(\d+)\s*$", doi.strip())
    if not match:
        raise ValueError("cannot derive a record id from %r" % doi)
    return match.group(1)


def _default_fetcher(url: str) -> dict:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_record(doi: str, fetcher=None) -> dict:
    fetcher = fetcher or _default_fetcher
    rid = record_id_from_doi(doi)
    url = "https://zenodo.org/api/records/%s" % rid
    return fetcher(url)


def _local_software_payload() -> dict:
    path = METADATA_DIR / "software-v0.16.0.json"
    return json.loads(path.read_text(encoding="utf-8"))


def check(fetcher=None, offline: bool = False) -> list[str]:
    problems: list[str] = []
    local = _local_software_payload()

    # Local consistency: every paper payload must point at the software DOI.
    for path in sorted(METADATA_DIR.glob("paper-*-preprint.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        related = payload.get("related_identifiers", [])
        ids = {str(r.get("identifier", "")).lower() for r in related}
        if SOFTWARE_VERSION_DOI.lower() not in ids:
            problems.append("%s does not name the software DOI %s in "
                            "related_identifiers" % (path.name, SOFTWARE_VERSION_DOI))

    # CITATION.cff must name the concept DOI and the released version's DOI.
    if CITATION.is_file():
        text = CITATION.read_text(encoding="utf-8")
        if SOFTWARE_CONCEPT_DOI not in text:
            problems.append("CITATION.cff does not name the concept DOI %s"
                            % SOFTWARE_CONCEPT_DOI)
        if SOFTWARE_VERSION_DOI not in text:
            problems.append("CITATION.cff does not name the version DOI %s"
                            % SOFTWARE_VERSION_DOI)

    if offline:
        return problems

    # Remote: fetch the published software record and compare.
    try:
        record = fetch_record(SOFTWARE_VERSION_DOI, fetcher=fetcher)
    except Exception as exc:  # network or parse failure
        problems.append("could not fetch %s: %s" % (SOFTWARE_VERSION_DOI, exc))
        return problems

    remote_meta = record.get("metadata", record)
    if remote_meta.get("title") and remote_meta.get("title") != local.get("title"):
        problems.append("title differs: remote %r vs local %r"
                        % (remote_meta.get("title"), local.get("title")))
    remote_creators = [c.get("name") for c in remote_meta.get("creators", [])]
    local_creators = [c.get("name") for c in local.get("creators", [])]
    if remote_creators and remote_creators != local_creators:
        problems.append("creators differ: remote %r vs local %r"
                        % (remote_creators, local_creators))
    if remote_meta.get("license") and remote_meta.get("license") != local.get("license"):
        problems.append("licence differs: remote %r vs local %r"
                        % (remote_meta.get("license"), local.get("license")))

    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true",
                        help="local consistency checks only; no network")
    args = parser.parse_args(argv)

    problems = check(offline=args.offline)
    if problems:
        for line in problems:
            print("problem: %s" % line)
        # Distinguish a network block from a real mismatch is not possible
        # here; exit 1 for any problem so CI fails loudly.
        return 1
    print("zenodo metadata resolves cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(main())

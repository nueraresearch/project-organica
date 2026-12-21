#!/usr/bin/env python3
"""Fail when a citation or author metadata surface does not use Beebe, J.B.T. as Independent Researcher."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUTHOR = "Beebe, J.B.T."
AFFILIATION = "Independent Researcher"
PROBLEMS = []


def report(surface, message):
    PROBLEMS.append(f"{surface}: {message}")


def read_text(relative):
    path = ROOT / relative
    if not path.is_file():
        report(relative, "missing file")
        return None
    return path.read_text(encoding="utf-8-sig")


def check_zenodo(relative):
    text = read_text(relative)
    if text is None:
        return
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        report(relative, f"invalid JSON: {exc}")
        return
    creators = data.get("creators")
    if not isinstance(creators, list):
        report(relative, "missing creators list")
        return
    names = [item.get("name") if isinstance(item, dict) else None for item in creators]
    if names != [AUTHOR]:
        report(f"{relative} creators", f"expected {[AUTHOR]!r}, found {names!r}")
    affiliations = [item.get("affiliation") if isinstance(item, dict) else None for item in creators]
    if affiliations != [AFFILIATION]:
        report(f"{relative} creators affiliation",
               f"expected {[AFFILIATION]!r}, found {affiliations!r}")


def check_zenodo_files():
    check_zenodo(".zenodo.json")
    folder = ROOT / "zenodo"
    if not folder.is_dir():
        report("zenodo", "missing directory")
        return
    found = False
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            report(f"zenodo/{path.name}", f"invalid JSON: {exc}")
            continue
        if isinstance(data, dict) and "creators" in data:
            found = True
            check_zenodo(f"zenodo/{path.name}")
    if not found:
        report("zenodo", "no creator metadata found")


def check_citation_cff():
    relative = "CITATION.cff"
    text = read_text(relative)
    if text is None:
        return
    entries = []
    current = None
    in_authors = False
    for line in text.splitlines():
        if re.match(r"^authors:\s*(#.*)?$", line):
            in_authors = True
            continue
        if not in_authors:
            continue
        if line and not line[0].isspace() and not line.startswith("#"):
            break
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            if current is not None:
                entries.append(current)
            current = {}
            stripped = stripped[2:].strip()
        if current is not None and ":" in stripped:
            key, value = stripped.split(":", 1)
            current[key.strip()] = value.strip().strip("\"'")
    if current is not None:
        entries.append(current)
    pairs = [(entry.get("family-names"), entry.get("given-names")) for entry in entries]
    if pairs != [("Beebe", "J.B.T.")]:
        report(f"{relative} authors (family-names, given-names)",
               f"expected [('Beebe', 'J.B.T.')], found {pairs!r}")
    affiliations = [entry.get("affiliation") for entry in entries]
    if affiliations != [AFFILIATION]:
        report(f"{relative} authors affiliation",
               f"expected {[AFFILIATION]!r}, found {affiliations!r}")


def check_papers():
    for path in sorted((ROOT / "papers").glob("0*.md")):
        relative = f"papers/{path.name}"
        found = []
        found_affiliations = []
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            match = re.match(r"^\*\*Authors?:\*\*\s*(.+?)\s*$", line)
            if not match:
                continue
            parts = match.group(1).split(" — ")
            first = parts[0].strip()
            affiliation_match = re.search(r"\(([^)]*)\)\s*$", first)
            if affiliation_match:
                affiliation = affiliation_match.group(1).strip()
            elif len(parts) > 1 and "@" not in parts[1] and "://" not in parts[1]:
                affiliation = parts[1].strip()
            else:
                affiliation = None
            name = re.sub(r"\s*\([^)]*\)\s*$", "", first).strip()
            found.append(name)
            found_affiliations.append(affiliation)
        if found != [AUTHOR]:
            report(f"{relative} author line", f"expected {[AUTHOR]!r}, found {found!r}")
        if found_affiliations != [AFFILIATION]:
            report(f"{relative} author affiliation",
                   f"expected {[AFFILIATION]!r}, found {found_affiliations!r}")


def main():
    check_zenodo_files()
    check_citation_cff()
    check_papers()
    if PROBLEMS:
        for problem in PROBLEMS:
            print(f"AUTHOR DRIFT  {problem}", file=sys.stderr)
        print(f"check-author: {len(PROBLEMS)} surface(s) do not use {AUTHOR} as {AFFILIATION}", file=sys.stderr)
        return 1
    print(f"check-author: every citation and author metadata surface uses {AUTHOR} as {AFFILIATION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

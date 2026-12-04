"""Validate ``CITATION.cff`` against the official Citation File Format 1.2.0
schema.

The Zenodo metadata check (``benchmarks/zenodo_metadata.py``) covers the
``.zenodo.json`` and ``zenodo/*.json`` records but never read ``CITATION.cff``,
so a malformed citation file could ship while every deposit check passed.  This
module closes that gap with a real parse and a real schema:

- the file is parsed by ``PyYAML`` (not a hand-written field scraper), and
- the parsed document is validated by ``jsonschema`` against the official CFF
  1.2.0 schema, vendored at ``benchmarks/cff-1.2.0.schema.json`` so the check
  is offline and pinned to the version this file declares.

    python -m benchmarks.citation_cff [--file CITATION.cff] [--schema PATH]

Exit status is 0 when the file is valid and 1 otherwise, with one line per
schema violation.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_FILE = REPO / "CITATION.cff"
DEFAULT_SCHEMA = REPO / "benchmarks" / "cff-1.2.0.schema.json"


def load_document(path: str | Path = DEFAULT_FILE) -> dict:
    """Parse a CFF file with a real YAML parser."""
    import yaml  # PyYAML, a dev dependency; see pyproject.toml

    text = Path(path).read_text(encoding="utf-8")
    document = yaml.safe_load(text)
    if not isinstance(document, dict):
        raise ValueError("%s did not parse to a mapping" % path)
    return document


def load_schema(path: str | Path = DEFAULT_SCHEMA) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_document(document: dict, schema: dict) -> list[str]:
    """Return the schema violations in one parsed CFF document.

    An empty list means the document conforms to the CFF 1.2.0 schema.
    """
    import jsonschema  # a dev dependency; see pyproject.toml

    validator = jsonschema.Draft7Validator(schema)
    problems: list[str] = []
    for error in validator.iter_errors(document):
        location = "/".join(str(part) for part in error.absolute_path) or "<root>"
        problems.append("%s: %s" % (location, error.message))
    return sorted(problems)


def check(path: str | Path = DEFAULT_FILE,
          schema_path: str | Path = DEFAULT_SCHEMA) -> list[str]:
    """Parse and validate one CFF file; return the problems (empty is valid)."""
    return validate_document(load_document(path), load_schema(schema_path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="validate and exit nonzero on problems (the default)")
    parser.add_argument("--file", default=str(DEFAULT_FILE),
                        help="CFF file to validate (default: CITATION.cff)")
    parser.add_argument("--schema", default=str(DEFAULT_SCHEMA),
                        help="CFF JSON schema (default: the vendored 1.2.0 schema)")
    args = parser.parse_args(argv)

    problems = check(args.file, args.schema)
    if problems:
        print("%s: does not conform to the CFF 1.2.0 schema" % args.file)
        for problem in problems:
            print("  - %s" % problem)
        return 1
    print("%s: valid against the CFF 1.2.0 schema" % args.file)
    return 0


if __name__ == "__main__":
    sys.exit(main())

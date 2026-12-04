"""``CITATION.cff`` must parse as YAML and satisfy the CFF 1.2.0 schema.

The Zenodo metadata check validates the ``.zenodo.json`` and ``zenodo/*.json``
records but never read ``CITATION.cff``, so a malformed citation file could
ship while every deposit check passed.  These tests parse the file with a real
YAML parser, validate it against the official CFF 1.2.0 schema with
``jsonschema``, and prove the validator fires on several classes of malformed
document rather than only ever passing.

Both ``PyYAML`` and ``jsonschema`` are declared in the ``dev`` extras in
``pyproject.toml``; ``pip install -e ".[dev]"`` in CI installs them.
"""

LAYER = "static"

import re
from pathlib import Path

from benchmarks import citation_cff

REPO = Path(__file__).resolve().parent.parent
CITATION = REPO / "CITATION.cff"

VERSION_DOI = "10.5281/zenodo.24815247"
CONCEPT_DOI = "10.5281/zenodo.24815245"


def _document() -> dict:
    return citation_cff.load_document(CITATION)


def _schema() -> dict:
    return citation_cff.load_schema()


def _problems(document: dict) -> list[str]:
    return citation_cff.validate_document(document, _schema())


def test_the_vendored_schema_is_the_cff_1_2_0_schema():
    schema = _schema()
    assert schema["$id"].endswith("/1.2.0/schema.json"), schema["$id"]
    assert schema["properties"]["cff-version"]["pattern"] == r"^1\.2\.0$"


def test_the_committed_citation_validates():
    problems = citation_cff.check(CITATION)
    assert problems == [], problems


def test_the_file_declares_cff_1_2_0():
    assert _document()["cff-version"] == "1.2.0"


def test_the_committed_citation_carries_the_software_dois():
    document = _document()
    values = {item["value"] for item in document["identifiers"]}
    assert {VERSION_DOI, CONCEPT_DOI} <= values
    # The top-level DOI must resolve for this exact file. An unreleased version has
    # no version DOI, so it names the concept DOI; a released one names its version
    # DOI. Reading the changelog keeps the rule true at the next bump instead of
    # pinning whichever state happened to hold when this test was written.
    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    heading = re.search(
        r"^##\s+\[?%s\]?[^\n]*$" % re.escape(str(document["version"])),
        changelog, re.M)
    assert heading, "CHANGELOG.md has no entry for " + str(document["version"])
    unreleased = "unreleased" in heading.group(0).lower()
    assert document["doi"] == (CONCEPT_DOI if unreleased else VERSION_DOI), (
        "this version is %s, so the top-level DOI must be %s"
        % ("unreleased" if unreleased else "released",
           CONCEPT_DOI if unreleased else VERSION_DOI))


def test_the_validator_rejects_a_missing_required_field():
    document = _document()
    del document["authors"]
    problems = _problems(document)
    assert any("authors" in problem for problem in problems), problems


def test_the_validator_rejects_an_unknown_top_level_field():
    document = _document()
    document["not-a-cff-field"] = True
    assert _problems(document), "an unknown top-level field must be rejected"


def test_the_validator_rejects_a_non_1_2_0_cff_version():
    document = _document()
    document["cff-version"] = "1.1.0"
    problems = _problems(document)
    assert any("cff-version" in problem for problem in problems), problems


def test_the_validator_rejects_an_identifier_without_a_value():
    document = _document()
    document["identifiers"] = [{"type": "doi"}]
    assert _problems(document), "an identifier with no value must be rejected"


def test_the_validator_rejects_a_malformed_doi():
    document = _document()
    document["doi"] = "https://doi.org/10.5281/zenodo.24815247"
    problems = _problems(document)
    assert any("doi" in problem for problem in problems), problems

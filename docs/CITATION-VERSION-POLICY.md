# Citation version policy

**Policy, adopted 2026-12-04.** This note settles one question and nothing else: which version
`CITATION.cff` names. It is a metadata-file policy, not a research decision — the decision graph
(`docs/decisions.json`) indexes decisions a registered question tallies, and no research question
asks how a citation file is maintained. The guard is the test suite, not that graph.

## The policy

**The citation names the working tree.** `CITATION.cff`'s `version` is the same number as
`organica.__version__` and `pyproject.toml`, at every commit, released or not. One declaration, one
number: a reader who copies the citation and installs this repository gets the version they cited.

What the rest of the file says follows from the version's changelog heading and from nothing else:

- while that heading says `(unreleased)` — no `date-released`, because there is no release date to
  name; top-level `doi` is the concept DOI `10.5281/zenodo.24815245`; the latest published record's
  version DOI (`10.5281/zenodo.24815247` for `v0.16.0`, released 2026-12-04) is named under
  `identifiers` with its release;
- once that heading carries a date — `date-released` is that date and the top-level `doi` is that
  release's version DOI;
- `identifiers` always carries both DOIs, the concept one labelled as such.

A bump moves `organica/__init__.py`, `pyproject.toml` and `CITATION.cff` together (AGENTS rule 10)
and drops `date-released` and the version DOI back to the concept DOI. A release changes only
`date-released` and the top-level `doi`; the version does not move until the next bump.

## What this rejects, and why

**Alternative: cite the latest released version, so a citation always resolves to a tagged
artifact.** Rejected: the file would then name a build this repository does not contain, and the
promise a citation makes — cite what you install — would be false until the next release. It also
needs two edits per release, one to lag the tree and one to catch up, which is what produced the
0.16.1 → 0.16.0 → 0.16.1 movement this note exists to stop.

**Alternative: keep a split with a comment explaining it.** Rejected: a comment is not a decision.
The split was tried for one day and reverted because three live documents restated it from memory
and disagreed with the file.

## What the guard checks

- `tests/test_versioning.py::test_the_citation_names_the_version_in_this_tree` — `CITATION.cff`'s
  `version` equals `organica.__version__`, and the package equals `pyproject.toml`; the version is
  valid SemVer 2, pre-1.0, and has a changelog entry.
- `tests/test_citation_cff.py::test_the_committed_citation_carries_the_software_dois` — both DOIs
  are present in `identifiers`, and the **top-level DOI is derived from the changelog heading**:
  the concept DOI while that heading says `(unreleased)`, the release's version DOI once the
  heading carries a date. It reads the changelog rather than a literal, so it stays true at the
  next bump.
- `tests/test_citation_cff.py` — the file parses as YAML and validates against the CFF 1.2.0
  schema, with controls proving the validator rejects a missing required field, an unknown field,
  a wrong `cff-version`, an identifier with no value and a resolver-URL DOI. The same parse and
  schema check runs standalone as `python tests/citation_cff.py --check`.
- `tests/test_release_line.py` — the manual, this policy's number and the installed package agree
  on the version; `tests/test_versioning.py` keeps rule 10's tag rule for a released version.

Nothing above edits a decision, a measurement or a release act: a citation can describe a release
only when the tree *is* that release.

# Release runbook — software first, then the preprints

**Status:** procedure. Nothing in it has been run. It exists because the Zenodo
GitHub app was authorised on 2026-11-29, so a GitHub release now mints a
permanent public DOI — and the order in which the records are published decides
what can still be linked afterwards.

**Who runs it:** the owner. The agent workspace has no `gh`, and a release is
the owner's act, not a maintenance step.

---

## 0. What this publishes

Three records, in this order:

1. **The software record** — the engine and the evidence record, minted
   automatically by a GitHub release. One command, no form.
2. **Paper 01** and **Paper 02** as preprints — deposited manually through
   Zenodo's form, `CC-BY-4.0`, from the packages already built.

**Why software first.** Until 2026-11-29 the order was papers first, so that the
software record's `isDocumentedBy` links resolved on the day it was minted. That
constraint is gone: a published Zenodo record's **metadata stays editable**, so
those links can be added once the paper DOIs exist. Files cannot be edited, only
versioned. Software first therefore costs nothing and buys a citable artifact on
the first day.

---

## 1. What cannot be undone

| Action | Reversible? |
|---|---|
| A published DOI | **No.** Registered with DataCite. A record cannot be deleted. |
| The files in a published record | **No.** Only a new version, which mints another DOI. |
| Title, description, licence, keywords, related identifiers | **Yes** — editable at any time, no new version. |
| Deleting the GitHub release | Does not remove the Zenodo record or its DOI. |
| Restricting access after publication | Hides files; the DOI and metadata still resolve. It is not a deletion. |

Consequence: every **irreversible** fact must be right before publishing.
Every reversible one can be corrected afterwards, so do not delay a release to
perfect a description — but do not publish a tree you have not checked.

---

## 2. Preconditions — all of them, in this order

1. **Licence split is committed and pushed.** `papers/LICENSE` exists, root
   `LICENSE` carries the scope note, and every manuscript carries a `License`
   line. Without this, the manuscripts are archived under an Apache-2.0 record
   permanently.
2. **`.zenodo.json` names no version of itself** and its `license`, `creators`,
   `title` and `communities` are correct. This file is the payload applied at
   mint time, whatever the release.
3. **Version agreement.** `pyproject.toml`, `organica/__init__.py` and
   `CITATION.cff` read the same version, and `v<version>` does not already exist
   at a different commit (rule 10).
4. **Engine identity:** `python -m benchmarks.engine_pin --check`.
5. **Cited artifacts:** `python -m benchmarks.deposit_bundle --check` → 0 missing
   at the commit being released.
6. **Suite green:** `python -m pytest tests -q`.
7. **The commit is the one you inspected:** `git rev-parse HEAD`, with nothing
   uncommitted.
8. **No paper DOIs exist yet.** Expected. They are added in §5.

If any item fails, the release stops and the failure is named. There is no
"release now, fix later" — §1 is why.

---

## 3. Cutting the release

```bash
git switch master && git pull --ff-only
git rev-parse HEAD                 # record this SHA; it is the record's identity
git log --oneline -1
git status --short                 # must be empty
git tag -a v0.16.0 -m "Project Organica v0.16.0 — the deposit snapshot"
git push origin v0.16.0
gh release create v0.16.0 \
  --title "Project Organica v0.16.0" \
  --notes "$(cat <<'NOTES'
v0.16.0 -- the deposit snapshot.

The engine and its preregistered evidence record, archived from this commit.
Zenodo mints a version DOI for this release and a concept DOI for all versions:
cite the concept DOI for the project, a version DOI for this tree.

The manuscripts under papers/ are licensed CC-BY-4.0 (papers/LICENSE); the
engine and campaign tooling are Apache-2.0 (LICENSE).

The cited-artifact check, the engine pin and the deposit schema validation all
passed at the tagged commit (see the preconditions above).
NOTES
)"
```

**The notes are inline and nothing else is needed.** The previous draft pointed
`--notes-file` at a path under `.scratch/`, which is gitignored and absent on a
fresh checkout, so the command would have failed at the one moment it matters.
If you keep a notes file anyway, `--notes-file <path>` replaces `--notes` and
the rest of the command is unchanged.

**A tag alone mints nothing.** The trigger is the release object.

**Which metadata is used:** root `.zenodo.json`, never
`zenodo/software-v0.16.0.json`. The latter is the manual fallback for creating
the record through Zenodo's form, and its notes say so.

**What the mint produces:** Zenodo downloads the repository at the tag as a ZIP,
applies root `.zenodo.json`, takes `version` from the tag, and publishes a record
with **two DOIs** — a *version DOI* for this release and a *concept DOI* for all
versions. Both are permanent. `CITATION.cff` should cite the concept DOI; a paper
citing one specific release cites the version DOI.

---

## 4. Immediately after the mint

1. Open the record and verify: title, creators and ORCIDs, `Apache-2.0` at record
   level, description, community, the ZIP's filename, and the version string
   (it must equal the tag).
2. Record both DOIs where they will be found: README badge, `CHANGELOG.md`, and a
   manual row.
3. **The commit that records the DOI must also bump the version.** Tagging
   `v0.16.0` at the tip and then committing anything leaves `v0.16.0` pointing at
   an older commit than HEAD, which rule 10 forbids. Bump to `0.16.1` (DOI
   recorded, no behaviour change) or `0.17.0` (further work) in the same commit
   as the DOI.

---

## 5. Then the preprints, then the links

1. Zenodo → New upload → type *Preprint*, licence `CC-BY-4.0`, upload the bundle
   from `.scratch/deposit/paper-01/`, metadata from `zenodo/paper-01-preprint.json`.
   Repeat for Paper 02.
2. **Edit the software record's metadata** (no new version): add each preprint DOI
   as `isDocumentedBy`, and add the software concept DOI to each paper record as
   `isSupplementedBy`.
3. Re-read §193 in the journal before the first exposure. A DOI is not a reader.

---

## 6. Failure modes and what each costs

| Mistake | Cost |
|---|---|
| Release cut before the licence split is committed | Manuscripts archived under an Apache-2.0 record — permanently, fixable only by a new version, which mints another DOI. |
| Release cut from a commit other than the inspected one | The archived tree is not the checked one. New version required. |
| `.zenodo.json` still naming an old version | A wrongly-labelled record. The title is editable; the DOI's landing page carried the error. |
| Two releases for one version | Two version DOIs for one tree. The concept DOI keeps the lineage; the citation must be the right one. |
| Tag pushed, no release created | Nothing minted. Inert, and safely reversible by deleting the tag. |
| Deleting the GitHub release to "undo" a mint | Does nothing to Zenodo. The DOI stays. |

---

## 7. Deliberately not in this runbook

No new experiments, no re-rendering, no second readiness review, no V2 work. §2
is the check. If something in §2 fails, that failure is the next task — not a
broader pass over the project.

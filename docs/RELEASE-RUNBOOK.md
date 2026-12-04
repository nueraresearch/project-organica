# Release runbook — software first, then the preprints

**Status:** procedure. Nothing in it has been run. It exists because the Zenodo
GitHub app was authorised on 2026-11-29, so a GitHub release now mints a
permanent public DOI — and the order in which the records are published decides
what can still be linked afterwards.

**Revised 2026-12-04:** §3 names the commit a tag must be cut at and sets out the
three routes to a record. Until this revision §3 said `git rev-parse HEAD` while
the generated checklist said `14194de…`, and the two could not both be followed.
Nothing in this file has been run either way.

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
   **at the commit being released**, which is the commit `SOFTWARE_REF` names and
   not necessarily `HEAD` (§3).
6. **Suite green:** `python -m pytest tests -q`.
7. **The commit is the one the deposit names and you inspected:** `$COMMIT` from
   §3, with nothing uncommitted.
8. **No paper DOIs exist yet.** Expected. They are added in §5.

If any item fails, the release stops and the failure is named. There is no
"release now, fix later" — §1 is why.

---

## 3. Which commit, and which route

**Executed 2026-12-04:** the release was cut — tag `v0.16.0` at `ea2a1d5`, GitHub
release, version DOI `10.5281/zenodo.24815247` — and the software record is
published. Master has **not** been bumped to 0.16.1, so rule 10's guard is red;
that is the one open item in this section, and the routes below are kept as the
decision record rather than as pending instructions.

**Reconciled later on 2026-12-04:** `SOFTWARE_REF` now names the tag's commit,
`ea2a1d5`. The bundle had been archived from `fadece4`, three commits before the
tag, so `01-software/` was not the tree the published record holds; it is now,
the manifest's `software_tag_cut` is `true`, and the generated checklist says the
software record already exists instead of telling the reader to mint one. That
also means §2.5 and §2.7 agree with the record by construction rather than by a
rebuild step. Do not publish `01-software/` as a second v0.16.0 record.

**The tag is cut at the commit the deposit was built from, not at `HEAD`.** Until
2026-12-04 this section said `git rev-parse HEAD`; the generated checklist said
`14194deb5a6e53ebabd018086677fae739dbaff2`. The checklist was right.
`benchmarks/deposit_bundle.py` archives `SOFTWARE_REF`, so the cited artifacts, the
checksums and the reproduction bundle were all computed there. `HEAD` is fourteen
commits later (`829b46d`, 2026-12-04). §2.5 and §2.7 ask that the released commit be
the deposit's, so a tag on `HEAD` would publish a tree whose checks passed somewhere
else — and `deposit_bundle --check` would be validating a tree that is not the
record. The two instructions agree only when the deposit has been rebuilt at the
commit being tagged, which is route C.

Resolve the commit from the bundle, never from memory:

```bash
git switch master && git pull --ff-only
COMMIT=$(python -c "from benchmarks import deposit_bundle as d; print(d.SOFTWARE_REF)")
git cat-file -e "$COMMIT^{commit}"              # it exists
git merge-base --is-ancestor "$COMMIT" HEAD     # and it is on master
python -m benchmarks.deposit_bundle --check     # 0 missing, at that commit
git status --short                              # empty
```

Three routes lead to a record. A record's **files** cannot be changed after
publication (§1), so the choice is which tree is frozen, not how it is described.

| Route | What it is | What it leaves behind |
|---|---|---|
| **A** | The record is created **by hand** from `zenodo-upload/01-software/` at `$COMMIT` | no tag; `software_commit` is the identifier; a later git tag mints the repository's own concept DOI, separate from this record |
| **B** | `v0.16.0` is tagged **at `$COMMIT`**, released, and master then bumps to 0.16.1 in the DOI commit | a tag fourteen commits behind master, and a permanent record whose own `CHANGELOG.md` heading and `CITATION.cff` comment call 0.16.0 unreleased (true of the file when this was written; the citation now names 0.16.0 as released — USER-MANUAL Action 76) |
| **C** | `HEAD` is prepared for release, the deposit is **rebuilt there**, and `v0.16.0` is tagged at that commit | a tag at master's tip; costs a full rebuild, and its own archiving caveat (3.3) |

**Recommendation for the 2026-12-06 deadline: route A.** Paper 01's front matter,
inside the PDF being uploaded, already states that the record is "archived from a
resolved commit rather than a tag"; a tag cut now would make that sentence false
inside the record that cites it, and a published file's bytes cannot be replaced.
The bundle is built and verified at `$COMMIT` — `--check` reports 0 missing, the
licence check passes, every checksum in `zenodo-upload/` matches — so A publishes
exactly what was checked and needs no commit, tag or version change.

**B is not recommended even though it is legal.** It publishes a tree that calls
itself unreleased, and §4.3's bump cannot repair that: the bump moves master, and
the record keeps the files it was published with. **C** is the only route that
opens a tag at master's tip, and it is more than a rebuild — see 3.3. If a tagged
record matters more than the deadline, take C *before* any record exists; a tag
cannot be retrofitted onto a record created by hand.

Whichever route runs, mint **one** software record. A second record for the same
tree is a second DOI for the same version.

### 3.1 Route A — the record created by hand

Zenodo → New upload → type *Software*, then:

1. Upload `zenodo-upload/01-software/project-organica-v0.16.0.tar.gz` and its
   `SHA256SUMS`.
2. Paste the metadata from `zenodo-upload/metadata/software-v0.16.0.json`.
3. Set **Version** to `0.16.0`, and make **Related identifiers** the repository
   URL plus the tree itself:
   `https://github.com/nueraresearch/project-organica/tree/$COMMIT`.
4. Publish, and copy both DOIs. Nothing needs bumping: with no tag, rule 10 is
   satisfied by the `(unreleased)` changelog heading. The DOI commit records the
   DOIs (§4.2) and **adds no tag**.

### 3.2 Route B — the tag at the deposit commit

```bash
git tag -a v0.16.0 "$COMMIT" -m "Project Organica v0.16.0 — the deposit snapshot"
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

**The tag is pushed before the release is created, so the release takes the tag's
commit.** Do not let `gh` create the tag: it would put the tag on the default
branch's tip, which is the tree this route exists to avoid.

`tests/test_versioning.py::test_a_released_version_is_checkable` fails from the
moment this tag exists until §4.3's bump commit lands — the tag is on an ancestor
while master still declares 0.16.0. That is why §4.3 is mandatory on this route,
not advisory.

### 3.3 Route C — release at `HEAD`, after a rebuild

This is what the pre-2026-12-04 §3 described, and it is the only route that opens
a tag at master's tip. It is a rebuild, not a re-tag:

1. Date the changelog heading: `## [0.16.0] — (unreleased)` becomes
   `## [0.16.0] — <tag date>`, and commit. A released heading with no tag fails
   `test_a_released_version_is_checkable`, so the commit, the push and the tag go
   out together.
2. Rebuild at that commit: `python -m benchmarks.paper_toolchain --install`, then
   `python benchmarks/render_papers.py && python -m benchmarks.deposit_bundle`
   with `ORGANICA_SOFTWARE_REF=<commit>`, then `python -m benchmarks.zenodo_upload`
   and its `--check`.
3. Then §3.2's tag and release, with `$COMMIT` the new commit, and §4.3's bump.

**C has a caveat the route table cannot show.** The archived commit cannot contain
its own SHA, so the archived `benchmarks/deposit_bundle.py` still defaults to the
*previous* deposit unless the pin is moved in a later commit — exactly the drift
that produced `14194de` versus `HEAD` in the first place. A reader who checks out
the tagged tree and runs `deposit_bundle --check` gets the older bundle. Route A
avoids this by naming the commit the tooling already pins.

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
   (it must equal the tag; on route A, the form's **Version** field reads 0.16.0
   and the identifier is `software_commit`).
2. Record both DOIs where they will be found: README badge, `CHANGELOG.md`, and a
   manual row.
3. **Routes B and C only — the commit that records the DOI must also bump the
   version.** On route A there is no tag, so there is nothing to move out from
   under master: record the DOIs and leave the version at 0.16.0 until a tagged
   release is cut. On B and C, tagging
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
| A tag cut at `HEAD` while the deposit was built at another commit | The record is a tree whose cited-artifact check, checksums and reproduction bundle were computed somewhere else. New version required. |
| A hand-created record, then a tag for the same tree | Two concept DOIs for one version. No repair; the citation must name one of them and say which. |
| Tag pushed, no release created | Nothing minted. Inert, and safely reversible by deleting the tag. |
| Deleting the GitHub release to "undo" a mint | Does nothing to Zenodo. The DOI stays. |

---

## 7. Deliberately not in this runbook

No new experiments, no re-rendering, no second readiness review, no V2 work. §2
is the check. If something in §2 fails, that failure is the next task — not a
broader pass over the project.

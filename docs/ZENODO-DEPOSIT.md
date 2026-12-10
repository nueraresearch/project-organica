# Zenodo deposit package

**Status (updated 2026-12-06): the software record and the three paper records are published.**

The GitHub release `v0.16.0` (id 468749472, published 2026-12-04T05:56:25Z at commit
`ea2a1d5`, tag `v0.16.0`) was picked up by the Zenodo GitHub app and minted the software
record:

- **Version DOI:** `10.5281/zenodo.24815247` (v0.16.0)
- **Concept DOI:** `10.5281/zenodo.24815245`

The record is published (state: done, submitted), carries the GitHub archive
`nueraresearch/project-organica-v0.16.0.zip`, and its metadata matches root `.zenodo.json`.
Its `isDocumentedBy` links to the three papers are **present** — added on 2026-12-04, they
point at the v1.0.1 concept DOIs `10.5281/zenodo.24836568`, `10.5281/zenodo.24836578` and
`10.5281/zenodo.24836587`, which resolve to the canonical paper records (a published
record's metadata stays editable, so the links could wait for the paper DOIs; its files
cannot be changed after upload).

**The three paper records (Papers 01, 02, 07) are published — each in two editions.**
Papers 01, 02 and 07 were deposited on 2026-12-04 through
`benchmarks/zenodo_deposit.py`, with the reproduction bundle included in the initial
deposit (single publish, MD5-verified on every upload). A revised (v1.0.1) deposit
followed about 24 minutes later and, because that revision ran before the script
supported `actions/newversion`, it created three further independent records instead of
three new versions. There are therefore **six records and six concept DOIs**, and the
v1.0.1 records are the **canonical** ones. Nothing was deleted. The next section records
what happened and what the records now declare; `papers/README.md` carries the DOIs a
reader should cite.

> **RELEASE HAZARD — 2026-11-29: the Zenodo GitHub app is authorised, so a DOI mints
> automatically.** Every GitHub **release** on this repository is now archived by Zenodo and
> minted as a permanent public DOI, with the metadata in the root `.zenodo.json` at that
> release's commit. **A DOI cannot be un-minted.** Nothing automated here can create one —
> `.github/workflows/` contains only `tests.yml`, which has no release step — so a mint can
> only come from a person or an agent running a release command. Two rules follow, and both
> are the owner's to waive: **(1) no GitHub release without an explicit decision naming the
> release and the version it mints; (2) the software record goes first and the three papers
> follow**, because one release mints that record and makes it citable the same day, and its
> `isDocumentedBy` links to the papers are added afterwards — a published record's metadata
> stays editable, while its files do not. The papers-first order this block carried until
> 2026-12-01 rested on the opposite belief, that the links could not be repaired; it is
> corrected here rather than quietly dropped. A tag alone mints nothing;
> the release object is the trigger. See *The route* below for the decision this supersedes, and
> `docs/RELEASE-RUNBOOK.md` — **software first** — for the procedure to follow when the
> time comes.

**Why Zenodo and not arXiv.** The owner's decision of 2026-10-30 was arXiv
first; the later decision superseded it, and Zenodo is the current venue. The
two are not exclusive — a Zenodo preprint DOI and an arXiv identifier can
co-exist on the same manuscript, and this package is written so that the
arXiv route can still be taken later without redoing the metadata.

## What is being deposited

| Record | Type | Version | Metadata file |
|---|---|---|---|
| The developmental-structure engine and its preregistered evidence record | software | **v0.16.0** — **published** 2026-12-04 from the `v0.16.0` GitHub release (id 468749472, commit `ea2a1d5`); version DOI `10.5281/zenodo.24815247`, concept DOI `10.5281/zenodo.24815245` | root `.zenodo.json` (release) / `zenodo/software-v0.16.0.json` (manual fallback) |
| Paper 01 — Developmental structure formation | publication (preprint) | **1.0.1, canonical** — `10.5281/zenodo.24836569`; 1.0.0 superseded — `10.5281/zenodo.24835964` | `zenodo/paper-01-preprint.json` |
| Paper 02 — Persistent structural provenance | publication (preprint) | **1.0.1, canonical** — `10.5281/zenodo.24836579`; 1.0.0 superseded — `10.5281/zenodo.24835982` | `zenodo/paper-02-preprint.json` |
| Paper 07 — When the Architecture's Own Theory Fails | publication (preprint) | **1.0.1, canonical** — `10.5281/zenodo.24836589`; 1.0.0 superseded — `10.5281/zenodo.24836000` | `zenodo/paper-07-preprint.json` |

## The six paper records: two editions, declared

Each paper has **two published records**, both from 2026-12-04:

| Paper | Canonical (v1.0.1) | Superseded (v1.0.0) |
|---|---|---|
| 01 | `10.5281/zenodo.24836569` | `10.5281/zenodo.24835964` |
| 02 | `10.5281/zenodo.24836579` | `10.5281/zenodo.24835982` |
| 07 | `10.5281/zenodo.24836589` | `10.5281/zenodo.24836000` |

**What happened.** The revised (v1.0.1) deposit ran about 24 minutes after the first, at a
commit where `benchmarks/zenodo_deposit.py` had no `actions/newversion` support and the
tracker `zenodo/latest_depositions.json` did not yet exist. It called
`create_deposition` three times, producing three more independent records instead of
three new versions of the existing ones. Each `/api/records/<id>/versions` reports
`total: 1`, and the two editions carry different `conceptrecid` values — the signature of
a duplicate rather than a version.

**Why nothing was deleted.** Zenodo lets an owner delete a record within 30 days of
publication, and that window was open when this was found (it closed on 2027-01-03). It
was not used: a DOI cannot be un-minted, so deletion leaves a tombstone page the DOI still
resolves to; the two editions hold different, real content (v1.0.1 is the patch-level
correction set); and each record's reproduction bundle carries all three paper PDFs, so a
deletion removes more than its own title suggests. Declaring the relation costs nothing
and keeps both landing pages truthful.

**What the records now say.** The v1.0.0 records carry `version: v1.0.0` and
`isObsoletedBy` the matching v1.0.1 record; the v1.0.1 records carry `version: v1.0.1` and
the inverse `obsoletes`. It was written once during the 2026-12-06 repair, through the
API and metadata only; no writer for it ships, because a second run would have nothing to
do. `python -m benchmarks.zenodo_deposit --verify` has a supersession section that
asserts all of it, so a later metadata edit which drops the pair fails there rather than
passing unnoticed. That audit runs in a clean checkout: the file checksums are the only
part that needs `zenodo-upload/` (gitignored, built on demand), and with the bundles
absent the file half reports `NOT CHECKED` while the DOI, state, version and
supersession checks still decide the exit code. **`--verify` also compares the live
metadata with the committed record, field by field.** A published record's metadata stays
editable in Zenodo's web interface, and such an edit changes no file here, so the
checksums cannot see it: every field of `zenodo/paper-0N-preprint.json` is compared with
what the record now says, and a reworded title, a changed description, a dropped keyword
or relation, or an unexpected extra field fails the audit. Two normalisations are
deliberate and stated in the output: the licence is compared case-insensitively because
the API lower-cases the SPDX id, and the keyword and relation lists are compared as sets
because their order carries no meaning. The four fields Zenodo assigns itself (`doi`,
`prereserve_doi`, `publication_date`, `imprint_publisher`) are named as not compared, and
so is `communities`, which neither the deposition endpoint nor the records endpoint
returns: a field the audit cannot compare is reported, never silently skipped. The
software record is not compared this way, because `zenodo/software-v0.16.0.json` is the
manual-fallback metadata rather than the record's source — the record is minted from root
`.zenodo.json`. So that the checksums are audited
somewhere other than a machine that happened to build the bundle,
`.github/workflows/zenodo-verify.yml` builds the deposit bundles and the upload set and
then runs the audit in CI, on deposit-path changes, weekly and on demand. That rebuild
also showed that three files of the reproduction bundle cannot be compared by checksum:
`ENVIRONMENT.json`, `REPRODUCE.md` and `SHA256SUMS.repro` carry the build date, the
platform, the Python version and the absolute toolchain paths, so a fresh build never
equals the published copy. They are required to be present and reported as `not
compared`; every file whose bytes come from the sources is still compared by checksum. `zenodo/paper-0N-preprint.json` carries
the same `obsoletes` entry, so the committed metadata matches the live record.

**What is not repairable.** The "Versions" grouping is a property of a concept chain, not
of metadata, so the v1.0.0 records will never appear as earlier versions of the v1.0.1
records. Publishing another copy to obtain that grouping would mint a seventh DOI and
repeat the defect; `--new-version`, which calls `actions/newversion`, is what prevents it
going forward, and `zenodo/latest_depositions.json` already tracks the canonical IDs.
**Cite the v1.0.1 records.**

**The software record carries v0.16.0, on whichever of two paths runs first.** If the GitHub
release is cut before the record exists, the tag names the version and Zenodo's integration
mints the record from root `.zenodo.json`. If the record is created by hand first, no tag
exists and the archive is taken from a resolved commit, whose SHA (`software_commit` in the
manifest) is the identifier. It carried v0.10.0 until 2026-11-02 and v0.12.0 from 2026-11-06, each time for the same
reason: the archived tree has to carry the evidence its own manuscripts cite. **The same check
moved it again on 2026-11-29.** Paper 02's reference-rate paragraph cites
`docs/self_sourced_reference.json` — the 0.0 % per-claim reference, re-derived on 2026-11-23
from the audit-trace probe's 0.16.0 arms — and that file is absent from **every** tag cut
before it: `v0.6.0` through `v0.12.0`, and `audit-trace-v1`. A `v0.12.0` tree therefore cannot
carry Paper 02 as it now stands, and `python -m benchmarks.deposit_bundle --check` reported
**41 cited, 1 missing**. The record is now archived from the resolved commit at version
**0.16.0** — the version `pyproject.toml`, `organica/__init__.py` and `CITATION.cff` already
declare, and whose changelog heading still reads *(unreleased)*. **Whether a tag is cut for
0.16.0 is the owner's release act, not a step in this document.** Until it is, the commit SHA
(`software_commit` in the manifest) is the identifier, which is the pattern the 0.11.0 archive
used; once it is, the tag is the identifier and `docs/RELEASE-RUNBOOK.md` is the procedure.
**Recommended 2026-12-04:** the record is created by hand from that commit, with no
tag — Paper 01's front matter already states the record is archived from a resolved
commit rather than a tag, the bundle is verified at it, and a tag cut there would
freeze a tree whose changelog heading still reads *(unreleased)*. The reasoning and
the two alternatives are `docs/RELEASE-RUNBOOK.md` §3.
The check now reports **0** missing.

**Corrected 2026-12-04, after that recommendation was written: the release path ran.**
`v0.16.0` was cut at `ea2a1d5` and minted the record (see the status block above), so the
hand-created alternative and the "until it is" reading are history. The manifest's
`software_commit` names the same tree the tag does, which is why the cited-artifact check
passes at both.

**Paper 07 was added on 2026-12-04, and the pin was moved to carry it.** The
manuscript and its `zenodo/paper-07-preprint.json` record are at `fadece4`, and
no later commit changes them; the renderer that produced its PDF is
`benchmarks/render_papers.py` in this tree. The pin names that commit, so the
archived tree carries the 9-page PDF the record describes and every artifact the
paper cites. That commit also simplifies the reproducible build: an experiment
showed that relative figure paths and `TEXINPUTS` were redundant, because
Pandoc resolves each figure link against the tree it runs in and
`\pdfsuppressptexinfo=15` in the template keeps the resolved path out of the
PDF — two builds of the same tree in two different directories give the same
three SHA-256s **when both build with the pinned toolchain** (pandoc 3.14,
archive SHA-256 `c5f4720c…`, and TinyTeX 2026.12, archive SHA-256
`9de970c5…`): `f6578ff6…` (Paper 01), `35a184ea…` (Paper 02) and `cc7a675b…`
(Paper 07). **Those three hashes are the build of this tree, not of the archive pin.**
Paper 01's §2.2 was corrected after `fadece4`, so a build at the pin reproduces
Papers 02 and 07 but an earlier Paper 01; `14719d8` is the last commit that
changes anything under `papers/`, and it reproduced all three. Rebuilt again on
2026-12-04 from the current `master` at `cc42db5`, which touches no manuscript
file, the pinned toolchain produced the same three files byte for byte:
`f6578ff6d613…` (374,593 bytes), `35a184ea2de3…` (412,706) and
`cc7a675b387c…` (296,088). The upload payload was regenerated from that build,
so it carries the current tree's PDFs — no upload is stale, and no build of
`fadece4` reproduces the uploaded Paper 01. **The software archive is taken from the
`v0.16.0` tag itself (`ea2a1d5`), not from `fadece4`:** the record was minted from
that release, so a bundle built at the earlier pin described a tree the record does
not hold, and the generated checklist told the owner to mint a second record there.
`zenodo-upload/MANIFEST.json` and `ENVIRONMENT.json` now name `ea2a1d5` as
`software_commit`, and the manifest's `software_tag_cut` is `true` — the bundle is
the tag's commit. The checklist says the software record already exists and that
`01-software/` verifies it, and `python -m benchmarks.zenodo_upload --check` fails
if it ever instructs a mint at that commit again. The same sources built with a different TeX Live 2026
installation produce different bytes and the same content, so those hashes name
the toolchain they belong to and `ENVIRONMENT.json` records the resolved tools
**and each pinned archive's SHA-256**.
Until the move, the pin (`766be96`) held an earlier `papers/07_...`
without the cited edition or the record, which is why the check ran there and
then had to be run again at the new pin — **0 missing both times**, but only the
second time over the tree the record names.  The three paper records keep their
order — 01, 02, then 07 — because 07 is the newest; a movement of the pin does
not reorder them.

**The engine is not frozen in this tree, and the record now says so.** The `v0.9.0` tag
remains the archival reference for the frozen Organica 1 engine and does not move, but the
working tree has advanced past it: the sleep path was rewritten into submodules, the
candidate-supersession amendment landed. Engine identity is enforced by a per-file hash pin
rather than by the tag: `docs/engine_pin.json` holds a SHA-256 for each of the **14** modules
under `organica/`, and `python -m benchmarks.engine_pin --check` fails when one is added,
removed or changed without the version bump that records it. The freeze test's engine-file
comparison, which had skipped at `>= 0.12.0`, was replaced by that pin on 2026-11-08.
`docs/V1-FREEZE.md` §6 records what changed and its measured effect. So the record describes the engine as it stands at the deposited commit,
and each paper's numbers belong to the builds recorded with their artifacts — not to this
tree.

`.zenodo.json` at the repository root is the file Zenodo's GitHub integration
reads when it mints a version DOI for a GitHub release. It carries the same
creator as the software record, but the integration does **not** apply its
`license` or `communities` fields to the minted record — the published record's
licence and community must be set in the dashboard. The tree's licence is dual:
Apache-2.0 for the engine and campaign tooling, CC BY 4.0 for the written work,
so a single `license` field cannot state it whole.

## The form, answered

### Every record

| Field | Value |
|---|---|
| Title | **the manuscript's own title, exactly as the PDF carries it.** A longer descriptive variant belongs in `description`: a record title that appears nowhere in the document is the drift the title guard exists to prevent, and `tests/test_pdf_titles.py` now fails if a record and its document disagree. The records for both papers carried such variants until 2026-11-02 and were reconciled. |
| Upload type | `software` for the engine; `publication` / `preprint` for the papers |
| Access right | `open` |
| Creators | Beebe, Jeremy Blain Thompson — Nuera RDL — ORCID `0009-0009-2394-9714` |
| Communities | Machine Learning — `a08bc0ac-2893-4afd-870a-a77bd348c84c` |
| Keywords | record-specific; see each metadata file |
| Related identifiers | the repository URL. **The software record is now published** from the `v0.16.0` GitHub release (version DOI `10.5281/zenodo.24815247`, concept DOI `10.5281/zenodo.24815245`); its `isDocumentedBy` links to the three papers are added at step 6 once their DOIs exist. Paper 07's record is a **third** paper record beside Papers 01 and 02, ordered last because it is the newest. |
| Notes | see each metadata file — the notes carry the freeze statement and the deposit's file list |
| Version | the release tag (software) or `1.0.0` (papers) — entered in the form, not in the JSON |

### Licensing

The engine is **Apache-2.0**: `LICENSE` in the repository is Apache-2.0 and
`CITATION.cff` already declares it.

The three papers carry **CC-BY-4.0**, which is Zenodo's default for a textual
work and the usual choice for a preprint. **Decided on 2026-10-31** under the
owner's delegation: the papers are textual works, not software, and CC-BY is
the licence a reader expects of a preprint — reuse permitted, attribution
required. The engine stays **Apache-2.0**, which is what `LICENSE` and
`CITATION.cff` already declare. If the owner later prefers Apache-2.0 for the
manuscripts too, change the `license` field in both paper metadata files and
re-run `python benchmarks/zenodo_metadata.py`.

**Decided on 2026-10-31, superseded 2026-11-29: the deposit order changed from the
papers first to the software record first.** The original reasoning was that a
preprint DOI establishes priority and can be cited in a journal submission, so
the software record could carry `isDocumentedBy` links that resolved on the day
it was minted — the reverse order was believed to leave a record pointing at DOIs
that did not exist yet. Authorising the Zenodo GitHub app changed the cost of
that wait: metadata stays editable after publication while files do not, so the
links can be added later at no cost, and software first buys a citable artifact
on the first day. `docs/RELEASE-RUNBOOK.md` §0 is the procedure; the manual step
for the three papers is unchanged, and the checklist `python -m
benchmarks.zenodo_upload` generates states the same order.

### The route — decided: manual deposit

Two facts were verified live on 2026-10-31, and both bore on the route. **The first has
since changed, and the correction is the more important half of this section.**

- **Superseded 2026-11-29: the Zenodo GitHub app is authorised.** On 2026-10-31 the
  repository had zero webhooks, so the app was not installed and no release could be
  picked up. The owner has now connected the repository, so the integration is live and
  **every future GitHub release mints a DOI automatically**. This is a lasting, one-way
  change to what a routine repository action means: a release is no longer packaging, it
  is a permanent public publication. The manual deposit decision recorded below therefore
  describes how the **papers** are to be deposited, not a claim that the release route is
  unavailable.
- **There is no v0.10.0 GitHub release.** `gh release list` shows releases
  only for v0.6.0, v0.7.0, v0.8.0 and v0.9.0; the `v0.10.0` *tag* is on the
  remote, but the release object was never created.

The release-based route therefore cannot mint anything today, and it would
require the owner to authorise the app — which is a step that would make
future releases mint DOIs without a further decision each time. **The manual
route is the decision:** deposit through the Zenodo web form, with the
metadata from the record files and the files from the bundles below. It
yields the same version-scoped DOI, it leaves the file list under the
owner's eyes, and it does not stand up an automatic minting pipeline that
nobody has asked for.

**No GitHub release exists for v0.10.0 or for v0.12.0.** Cutting one is the
owner's act and it is one step from publishing, so it was not done here. The
repository's own statements say which thing they mean, so the gap is recorded
rather than papered over: **0.16.0 is the latest cut version and the latest
published release — tagged `v0.16.0` at `ea2a1d5` and released 2026-12-04 — and
0.12.0 remains an earlier cut, dated and tagged at `5804e60` on 2026-11-06.**
**Corrected 2026-12-04:** this paragraph said 0.12.0 was the latest cut version and
v0.9.0 the latest published release; both were overtaken by the v0.16.0 release.
**Corrected 2026-11-29: the `v0.12.0` tag ref *is* on the remote.**
`git ls-remote --tags origin` returns `v0.12.0` (`df56bc2`, peeled to
`5804e60`), so the earlier note that it stopped at `v0.10.0` plus
`audit-trace-v1` is superseded. **A tag is still not a release.** No release
object exists for `v0.10.0` or for `v0.12.0`, so the Zenodo integration route
would mint nothing from the ref alone; cutting a release remains the owner's
separate step, recorded in `docs/RELEASE-GATE-0.13.0.md` section 3b. The
bundles below are built from the resolved commit and the manifest records it,
so nothing here waits on a tag or a release.

### The files

The bundles are built by one command:

```
python -m benchmarks.deposit_bundle
```

which writes `.scratch/deposit/`, one directory per record, each with its
files, a `SHA256SUMS` and a `DEPOSIT-MANIFEST.json`. The manifest is
`.scratch/deposit/MANIFEST.json`.

The upload payload is assembled in one place by `python -m benchmarks.zenodo_upload`:
`zenodo-upload/` holds the five bundles under numbered directories, the four metadata
files under `metadata/`, a checksummed `MANIFEST.json` and a `README.md` checklist naming
the files and the order to upload them in (the software record first, then the three papers;
the paper DOIs are added to the record's metadata afterwards). The directory is gitignored;
`--check` recomputes every checksum.

**Software record (v0.16.0).** the source tree at the archived commit, as one archive,
plus the checksums and the manifest:

| File | |
|---|---|
| `project-organica-v0.16.0.tar.gz` | `git archive` of the tree at the archived commit |
| `SHA256SUMS` | checksums of the record's files |
| `DEPOSIT-MANIFEST.json` | the record's metadata and its file list |

**Paper records.** Each carries the manuscript as PDF and as Markdown, its
figures as vector PDF, the checksums and the manifest. Paper 01 carries
`figure_p01_acquisition`, `figure_p01_adjacent_differences`,
`figure_p01_capacity_sweep`, `figure_p01_displacement_curve` and
`figure_p01_phase_k_families`; Paper 02 carries `figure_p02_cognition_window`,
`figure_p02_reconstruction_arms` and `figure_p02_self_sourcing`.

**The reproduction bundle is not a fourth record.** `.scratch/deposit/reproduction/`
holds `REPRODUCE.md`, `ENVIRONMENT.json`, both rendered PDFs and their `SHA256SUMS`. It
names the archived commit, the Python/pandoc/pdfLaTeX versions that built the papers, the
four commands that regenerate the figures and the PDFs in order, and each paper's expected
page count, size and hash. It is uploaded with the two paper records — it is the material a
reviewer needs in order to check one, not a deposit in its own right.

The PDF build is

```
python benchmarks/render_papers.py
```

which writes `papers/build/01_developmental_structure_formation.pdf` and
`papers/build/02_persistent_structural_provenance.pdf` (see
`docs/PDF-PIPELINE.md`); the figures are the same SVGs the repository holds,
converted to vector PDF by the same tool.

**The file list is checked against the manuscripts.** The deposit checklist
asked whether the deposit carries the artifacts the manuscript actually
cites. `python -m benchmarks.deposit_bundle --check` parses both manuscripts for the
`docs/` artifacts they name and asks whether each is inside the tree the
software record carries:

```
python -m benchmarks.deposit_bundle --check
```

The check prints the number of cited artifacts and fails if one is missing, so
**no count is repeated here by hand**: a manuscript cannot cite evidence the
software record does not carry.

### After the paper DOIs exist

Add each preprint DOI to the software record as `isDocumentedBy`, and add the
software record's DOI to each paper as `isSupplementedBy`. **The software DOI
already exists, and all three paper metadata files already name it:** version
DOI `10.5281/zenodo.24815247` for the published `v0.16.0` record (released
2026-12-04) and concept DOI `10.5281/zenodo.24815245` for the record as a
whole. Which DOI a citation names at each state is fixed in
[`CITATION-VERSION-POLICY.md`](CITATION-VERSION-POLICY.md). What stays open
until the paper DOIs are minted is the **reverse** link: `isDocumentedBy` on
the software record names the papers, and a paper DOI cannot be added before
it exists.

## Before publishing — checklist

**Decided and done on 2026-10-31** (the owner's delegation, *"do not deposit
yet; use your best judgement on the rest"*):

- [x] **The papers' licence: CC-BY-4.0.** Zenodo's default for a textual
      work and the expected licence for a preprint. The engine stays
      Apache-2.0.
- [x] **The route: manual deposit** through the Zenodo web form. *As decided on
      2026-10-31*, the Zenodo GitHub app was **not** authorised — the repository had
      **zero webhooks**, verified live — so the release-based route could not mint
      anything. **Superseded 2026-11-29: the app is authorised and releases now mint
      automatically**; the manual route stands for the two paper records, and no release
      is cut before they exist (see the release hazard above).
- [x] **No GitHub release is cut for v0.10.0.** It is the owner's act and
      one step from publishing. *(The sentence that stood here — that 0.10.0 is the
      latest cut version and v0.9.0 the latest published release — was true on
      2026-10-31 and is superseded: **0.16.0** is the latest cut version and the
      latest published release, tagged `v0.16.0` at `ea2a1d5` on 2026-12-04.)*
- [x] **The order: the software record first, then the paper records**
      (superseded 2026-11-29; papers first was the decision of 2026-10-31). The
      `isDocumentedBy` links are added to the record's metadata afterwards,
      which stays editable after publication.
- [x] **`python benchmarks/zenodo_metadata.py` passes.** All four metadata
      files conform to Zenodo's published deposit schema.
- [x] **The file list is checked against the manuscripts.**
      `python -m benchmarks.deposit_bundle --check` reports every cited
      artifact present in the archived tree (it prints the count and fails on
      a missing one).
- [x] **The software record is archived at v0.16.0 from a resolved commit** (no tag — a
      release is the owner's act), because Paper 02 cites `docs/self_sourced_reference.json`
      and no earlier tag carries it; the manifest records that commit. **Moved 2026-11-29.**
- [x] **The bundles are built and checksummed** by
      `python benchmarks/deposit_bundle.py`, under `.scratch/deposit/`.
- [x] **The reproduction bundle is built** (2026-11-02): commit, environment, the four
      regenerating commands and the three PDFs, with checksums, under
      `.scratch/deposit/reproduction/`; `tests/test_deposit_bundle.py` asserts that the
      PDFs it carries are the same files the paper records list.

**Still the owner's, and only these:**

- [x] **Software record published.** The GitHub release `v0.16.0` minted it via the Zenodo
      GitHub app: version DOI `10.5281/zenodo.24815247`, concept DOI `10.5281/zenodo.24815245`.
      `isDocumentedBy` links to the three papers are added at step 6 below, once their DOIs exist.
- [ ] **Publish the three papers.** Upload each paper's bundle and its metadata file through
      the Zenodo web form, attaching `05-reproduction/`'s `REPRODUCE.md` and `ENVIRONMENT.json`
      to each paper. This is the step that mints the paper DOIs. Order: Paper 01, then 02, then 07.
- [ ] **Update the ORCID record's GitHub URL.** It still points at
      `github.com/nuerainc`; the live organization is
      `github.com/nueraresearch`. This is an owner action in the ORCID
      interface and nothing in this repository can change it. The repository
      itself is consistent — `nuerainc` appears nowhere but in one historical
      session transcript and in this line.
- [ ] **After publishing the papers**, record each DOI in `CITATION.cff`, in each
      manuscript's own header, and in `CHANGELOG.md`. The software record's DOI is now known
      (`10.5281/zenodo.24815247`) and is added to each paper record as `isSupplementedBy`
      at upload time; each paper's DOI is added to the software record as `isDocumentedBy`
      after it is minted (step 6 in `zenodo-upload/README.md` §6).

**Not needed for this deposit, and therefore not done:** cutting a GitHub release for
v0.10.0. **The other half of that sentence is now out of date:** the decision it was
waiting on — whether releases should mint DOIs automatically — **was taken on 2026-11-29,
and the Zenodo GitHub app is authorised.** The consequence is the release hazard at the top
of this document: a release now mints a permanent DOI, so no release is cut until the two
paper records exist.

## What was read, and how far

The metadata here is written against Zenodo's own documentation, read on
2026-10-31:

- **The deposit JSON schema**, fetched from Zenodo's repository
  (`zenodo/modules/deposit/jsonschemas/deposits/records/legacyrecord.json`).
  Read in full: the field names, the `additionalProperties: false` rule, the
  `upload_type` and `publication_type` enums, the `related_identifiers`
  `scheme` and `relation` enums, and the creator object shape. The schema
  sets `additionalProperties: false`, so a field name that is not in it is a
  field the deposit form will reject.
- **The GitHub-integration section** of Zenodo's developer documentation, read
  in full: that a `.zenodo.json` file at the repository root overrides the
  metadata Zenodo would otherwise take from the GitHub release, and the
  example `.zenodo.json` body.
- **Zenodo's general policies**, read in full: all file formats are accepted,
  the size limit is 50 GB per record, metadata is stored as JSON against a
  published schema, a licence is required for every publicly available file,
  and metadata is licensed CC0.
- **The communities API**, queried live for "machine learning". Three
  communities carry that title: `a08bc0ac-2893-4afd-870a-a77bd348c84c`,
  `f1d92ab1-327a-4b0c-be4a-6b656d06ee4b` and
  `c621d105-21f1-4ce1-98c3-750eac56d27d`. The first is used here; the owner
  may prefer another, and the identifier is a one-line change in each
  metadata file.

Nothing in this package was recalled from memory. The ORCID identifier, the
repository URL, the licence and the release list were each read from the
repository itself (`CITATION.cff`, `LICENSE`, `git tag`), and the community
identifier was read from Zenodo's API.

## Files in this package

- `.zenodo.json` — metadata for the GitHub-release integration.
- `zenodo/software-v0.16.0.json` — the software record's **manual-fallback** metadata, used only if the record is created through Zenodo's form. The normal path mints it from the GitHub release, which applies root `.zenodo.json`; see `docs/RELEASE-RUNBOOK.md`.
- `zenodo/paper-01-preprint.json` — Paper 01's record metadata.
- `zenodo/paper-02-preprint.json` — Paper 02's record metadata.
- `zenodo/paper-07-preprint.json` — Paper 07's record metadata (PDF and Markdown only; it has no figures).
- `benchmarks/zenodo_metadata.py` — validates every metadata file against
  Zenodo's published schema, fetching the schema from Zenodo's repository and
  caching it under `.scratch/`.
- `benchmarks/deposit_bundle.py` — builds the five bundles, their checksums
  and their manifests, and checks the deposit's file list against the
  artifacts the manuscripts cite.
- `docs/PDF-PIPELINE.md` — how the PDFs are built.
- `.scratch/deposit/reproduction/` — the reproduction bundle (generated, not versioned).

→ `.zenodo.json`; `zenodo/`; `benchmarks/zenodo_metadata.py`;
`docs/PDF-PIPELINE.md`; `CITATION.cff`; `LICENSE`.

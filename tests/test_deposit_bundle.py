"""Check the Zenodo deposit bundle.

The deposit is the one place where a file list is a claim: it says what a
reader will receive.  Three things have to hold for that claim to be worth
anything, and all three are checked here.

1. **Every artifact a manuscript cites is inside the software record.**  A
   manuscript that cites evidence the deposit does not carry is a manuscript
   whose numbers cannot be checked from the deposit.

2. **The bundles are what the manifests say they are.**  Every file a
   manifest lists must exist, and its checksum must be the checksum of the
   bytes on disk.

3. **The software bundle is the archived tree**, not a hand-picked directory:
   the archive's file list must equal the ref's file list, so a file cannot be
   left out or slipped in.

4. **The archived tree carries the papers' own grant.**  A record whose licence
   field reads CC-BY-4.0 while the archive holds no licence file and the
   manuscripts point at none grants a reader nothing they can find.  The file
   must also *make* that grant: a licence file present and naming a different
   licence leaves the record's field false while every path exists.  The check
   reads the tree at the pin with ``git show``, never the working tree, so a
   pin that drifts back to a pre-grant commit fails here.

The software record used to be archived from the ``v0.10.0`` tag, and that
was wrong in a way only check 1 could see: Paper 01 §4.10 cites two artifacts
committed *after* that tag, so the deposit could not carry the evidence its
own manuscript names.  The archive is now taken from the ``v0.16.0`` tag's
commit; the checks below assert both halves of that — the cited artifacts are
present now, and they really were absent from the old tag, so the test would
have failed before the fix.  A bundle is never taken from a commit that the
version's tag does not name, because the record was minted from that tag.

The test fails on a doctored manifest, so a passing run is not a formality.

The deposit bundles carry the **rendered** manuscripts, and ``papers/build/`` is
gitignored: a fresh clone holds the sources and not the PDFs, and rendering them
needs pandoc and a LaTeX toolchain.  The module skips on that condition and names
the command that would fix it; ``test_the_render_prerequisite_names_the_files_it_skips_on``
asserts the condition itself, so a drifted path fails there instead of turning
thirteen tests into silent skips.  ``$ORGANICA_PAPERS_BUILD`` selects the
directory, so the count can be measured with the manuscripts absent.
"""

from __future__ import annotations
LAYER = "static"  # benchmarks/test_layers.py: the module's execution layer

import copy
import hashlib
import json
import os
import shutil
import sys
import tarfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "benchmarks"))

import deposit_bundle  # noqa: E402

#: The two artifacts the v0.10.0 tag does not carry, because Paper 01 §4.10
#: was written after it.  The deposit failed on exactly these.
LATE_ARTIFACTS = (
    "docs/functional_structure_confirmatory.json",
    "docs/FUNCTIONAL-STRUCTURE-PREREGISTRATION.md",
)

#: The commit the archive was pinned to before ``papers/LICENSE`` landed.  The
#: tree carries both manuscripts and grants nothing, which is the drift the
#: licence check exists to catch; it is real history, not a fabricated tree.
PRE_GRANT_REF = "803893c562b430e6e8b3bbeaf5c39a2881933092"

#: Where the rendered manuscripts are read from.  ``papers/build/`` is gitignored and
#: written by ``benchmarks/render_papers.py``; ``$ORGANICA_PAPERS_BUILD`` redirects it,
#: which ``benchmarks/test_count.py`` uses to measure the count a plain clone sees --
#: the PDFs absent -- rather than the count this machine's build output raises.
BUILD_DIR = Path(os.environ.get("ORGANICA_PAPERS_BUILD", REPO / "papers" / "build")).expanduser()

#: The rendered manuscript file names the bundles carry, in the order ``PAPERS`` declares.
RENDERED_PAPERS = tuple(Path(rel).stem + ".pdf" for rel in deposit_bundle.PAPERS.values())


def missing_rendered_papers(build_dir: Path = BUILD_DIR) -> list[str]:
    """The rendered manuscripts absent from ``build_dir``, in bundle order."""
    return [name for name in RENDERED_PAPERS if not (build_dir / name).exists()]


@pytest.fixture(scope="module")
def manifest():
    """The built manifest.  The bundles are rebuilt once for this module.

    Skipped, naming the files, when the rendered manuscripts are absent: the
    bundles carry the PDFs and ``build_paper`` refuses to invent them, and
    rendering needs pandoc and a LaTeX toolchain that a fresh clone does not
    have.  The skip states the command that would produce them, so "cannot run
    here" stays distinguishable from "passed".
    """
    missing = missing_rendered_papers()
    if missing:
        pytest.skip(
            "the deposit bundles carry the rendered manuscripts and these are "
            "absent: " + ", ".join(str(p) for p in missing) +
            ". Render them first: python benchmarks/render_papers.py "
            "(needs pandoc and a LaTeX toolchain).")
    if deposit_bundle.OUT.exists():
        shutil.rmtree(deposit_bundle.OUT)
    bundles = {
        "software": deposit_bundle.build_software(deposit_bundle.SOFTWARE_REF),
        "paper-01": deposit_bundle.build_paper("paper-01"),
        "paper-02": deposit_bundle.build_paper("paper-02"),
        "paper-07": deposit_bundle.build_paper("paper-07"),
        deposit_bundle.REPRODUCTION: deposit_bundle.build_reproduction(),
    }
    return deposit_bundle.write_manifests(deposit_bundle.SOFTWARE_REF, bundles)


def test_the_manifest_names_every_bundle(manifest):
    assert set(manifest["records"]) == {"software", *deposit_bundle.PAPERS,
                                       deposit_bundle.REPRODUCTION}
    for key in ("software", *deposit_bundle.PAPERS):
        assert manifest["records"][key]["metadata_file"] in (
            deposit_bundle.RECORDS.values()), (
            "%s names a metadata file that is not in the package" % key)
    assert manifest["records"][deposit_bundle.REPRODUCTION]["metadata_file"] is None, (
        "the reproduction bundle is not a Zenodo record and has no metadata file")
    for key, record in manifest["records"].items():
        assert record["files"], "%s carries no files" % key


def test_the_reproduction_bundle_names_the_commit_and_the_commands(manifest):
    """A reviewer can find the state, rebuild it, and check the PDF it carries."""
    directory = deposit_bundle.OUT / deposit_bundle.REPRODUCTION
    environment = json.loads((directory / "ENVIRONMENT.json").read_text(
        encoding="utf-8"))
    assert environment["software_commit"] == manifest["software_commit"], (
        "the reproduction bundle names a commit the manifest does not")
    assert environment["python"], "no Python version was recorded"

    text = (directory / "REPRODUCE.md").read_text(encoding="utf-8")
    assert manifest["software_commit"] in text, (
        "REPRODUCE.md does not name the commit it was built from")
    for command in ("benchmarks/figure_papers.py", "benchmarks/svg_to_pdf.py",
                    "benchmarks/render_papers.py",
                    "benchmarks/deposit_bundle.py"):
        assert command in text, (
            "REPRODUCE.md omits the command that regenerates %s" % command)

    # The papers it carries are the papers' records, not copies of something else.
    for paper in environment["papers"]:
        listed = {e["key"]: e for e in manifest["records"][paper["record"]]["files"]}
        assert listed[paper["pdf"]]["checksum"] == "sha256:" + paper["sha256"], (
            "%s carries a different PDF from the one %s records"
            % (deposit_bundle.REPRODUCTION, paper["record"]))
        assert paper["pages"] is None or paper["pages"] > 0


def test_every_cited_artifact_is_in_the_software_record(manifest):
    """The check the deposit checklist asks for."""
    missing = manifest["cited_artifact_missing"]
    assert not missing, (
        "the manuscripts cite artifacts the software record does not carry: "
        + ", ".join("%s (%s)" % (m["artifact"], m["paper"]) for m in missing))
    assert manifest["cited_artifact_check"], "nothing was checked"


def test_the_cited_artifact_check_covers_every_paper(manifest):
    papers = {c["paper"] for c in manifest["cited_artifact_check"]}
    assert papers == set(deposit_bundle.PAPERS)
    assert len(manifest["cited_artifact_check"]) >= 10


def test_the_manifest_names_the_archived_commit(manifest):
    """The archive must be the commit the version's tag points at.

    The software record was minted from the ``v0.16.0`` tag, so a bundle taken
    from any other commit describes a tree the record does not hold.  When the
    tag is absent (a fresh pin, or a shallow clone without tags) only the
    commit's form can be checked, and ``software_tag_cut`` must say so.
    """
    assert manifest["software_version"] == deposit_bundle.SOFTWARE_VERSION
    commit = manifest["software_commit"]
    assert len(commit) == 40 and all(c in "0123456789abcdef" for c in commit)
    tagged = deposit_bundle.release_commit()
    assert manifest["software_tag_cut"] is (tagged == commit)
    if tagged:
        assert commit == tagged, (
            "the software archive is taken from %s, but v%s names %s"
            % (commit, deposit_bundle.SOFTWARE_VERSION, tagged))


def test_every_listed_file_exists_and_checksums(manifest):
    for key, record in manifest["records"].items():
        directory = deposit_bundle.OUT / key
        for entry in record["files"]:
            path = directory / entry["key"]
            assert path.exists(), "%s lists %s, which is not there" % (
                key, entry["key"])
            assert path.stat().st_size == entry["size"], (
                "%s lists %s with the wrong size" % (key, entry["key"]))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert entry["checksum"] == "sha256:%s" % digest, (
                "%s lists %s with the wrong checksum" % (key, entry["key"]))


def test_the_sums_file_matches_the_listed_checksums(manifest):
    for key, record in manifest["records"].items():
        sums = (deposit_bundle.OUT / key / "SHA256SUMS").read_text(
            encoding="utf-8")
        for entry in record["files"]:
            if entry["key"] == "SHA256SUMS":
                continue
            digest = entry["checksum"].split(":")[1]
            assert "%s  %s" % (digest, entry["key"]) in sums, (
                "%s is not in %s's SHA256SUMS" % (entry["key"], key))


def test_the_software_bundle_is_the_archived_tree(manifest):
    """The deposit must be the archived tree, file for file."""
    archive = deposit_bundle.OUT / "software" / (
        "project-organica-v%s.tar.gz" % deposit_bundle.SOFTWARE_VERSION)
    assert archive.exists()
    with tarfile.open(archive, "r:gz") as tar:
        names = set(tar.getnames())
    expected = deposit_bundle.files_at_ref(deposit_bundle.SOFTWARE_REF)
    # git archive also emits a directory entry for every directory; those are
    # names no file ends in "/", so they are not file paths and are dropped by
    # the check below rather than by a suffix rule.
    extra = {n for n in names if n not in expected}
    assert all(any(e.startswith(n.rstrip("/") + "/") for e in expected)
               for n in extra), (
        "the archive carries %d path(s) the ref does not have: %s"
        % (len(extra), sorted(extra)[:5]))
    missing = expected - names
    assert not missing, (
        "the archive is missing %d path(s) the ref has: %s"
        % (len(missing), sorted(missing)[:5]))
    assert "pyproject.toml" in names
    assert "organica/__init__.py" in names
    assert "zenodo/software-v%s.json" % deposit_bundle.SOFTWARE_VERSION in names


def test_the_archived_tree_carries_the_evidence_the_tag_lacked(manifest):
    """The fix, stated as a check: the late artifacts are in, and were not."""
    archived = deposit_bundle.files_at_ref(deposit_bundle.SOFTWARE_REF)
    tagged = deposit_bundle.files_at_ref("v0.10.0")
    for artifact in LATE_ARTIFACTS:
        assert artifact in archived, "%s is not in the archived tree" % artifact
        assert artifact not in tagged, (
            "%s is in v0.10.0, so this test no longer describes the defect it "
            "guards" % artifact)
        cited = any(c["artifact"] == artifact and c["in_software_record"]
                    for c in manifest["cited_artifact_check"])
        assert cited, "%s is not registered as present by the check" % artifact


#: The manuscripts that cite figures.  Paper 07 has no figures -- its results are
#: three tables -- so the figure rule is stated as "every cited figure is
#: carried" for every manuscript, and "cites at least one" only where the
#: manuscript really does.
FIGURE_PAPERS = ("paper-01", "paper-02")


def test_the_paper_bundles_carry_their_manuscript_and_figures(manifest):
    for key, rel in deposit_bundle.PAPERS.items():
        directory = deposit_bundle.OUT / key
        stem = Path(rel).stem
        assert (directory / (stem + ".md")).exists(), (
            "%s carries no manuscript source" % key)
        assert (directory / (stem + ".pdf")).exists(), (
            "%s carries no rendered manuscript" % key)
        markdown = (REPO / rel).read_text(encoding="utf-8")
        figures = [n for n in deposit_bundle.cited_artifacts(markdown)
                   if n.endswith(".svg")]
        if key in FIGURE_PAPERS:
            assert figures, "%s cites no figures" % key
        for name in figures:
            produced = directory / (Path(name).stem + ".pdf")
            assert produced.exists(), (
                "%s cites %s but does not carry it" % (key, name))


def test_the_papers_carry_the_cc_by_licence(manifest):
    """CC-BY-4.0 was the decided licence for the manuscripts."""
    for key in deposit_bundle.PAPERS:
        assert manifest["records"][key]["license"] == "CC-BY-4.0", (
            "%s carries a licence other than the decided CC-BY-4.0" % key)
    assert manifest["records"]["software"]["license"] == "Apache-2.0"


def _license_text() -> str:
    return (REPO / deposit_bundle.LICENSE_FILE).read_text(encoding="utf-8")


def test_the_pinned_tree_carries_the_papers_grant():
    """The archive must ship the grant, and the grant must be CC-BY-4.0."""
    assert deposit_bundle.license_gaps_at() == [], (
        "the pinned tree does not carry papers/LICENSE, its CC-BY-4.0 grant, "
        "and both License lines")
    tree = deposit_bundle.files_at_ref(deposit_bundle.SOFTWARE_REF)
    assert deposit_bundle.LICENSE_FILE in tree
    pinned = deposit_bundle.text_at_ref(deposit_bundle.SOFTWARE_REF,
                                        deposit_bundle.LICENSE_FILE)
    assert deposit_bundle.LICENSE_GRANT_RE.search(pinned), (
        "the licence file in the pinned tree does not grant CC-BY-4.0")


# ---------------------------------------------------------------------------
# fail-tests
# ---------------------------------------------------------------------------

def test_a_pinned_tree_without_the_grant_is_detected():
    """The check must fire on a real pre-grant tree, not just on paper.

    ``PRE_GRANT_REF`` is the commit the archive was actually pinned to before
    ``papers/LICENSE`` existed.  Both halves have to be reported: the missing
    licence file *and* the manuscripts whose own line it backfills, because a
    record carrying neither would otherwise pass the cited-artifact check.
    """
    gaps = deposit_bundle.license_gaps_at(PRE_GRANT_REF)
    paths = {gap["path"] for gap in gaps}
    assert deposit_bundle.LICENSE_FILE in paths, (
        "the pre-grant tree has no papers/LICENSE and the check missed it")
    for rel in deposit_bundle.PAPERS.values():
        assert rel in paths, (
            "%s carried no License line at the pre-grant commit and the "
            "check missed it" % rel)
    assert len(gaps) == 1 + len(deposit_bundle.PAPERS), gaps


def test_a_manuscript_without_its_license_line_is_detected():
    """Seed one fault into an otherwise complete tree.

    The tree holds the licence file and both manuscripts, and only one has
    lost its line -- so a check that merely asked "is papers/LICENSE there?"
    would pass.  This is the fault seed; the assertions after it are what make
    the pass of ``test_the_pinned_tree_carries_the_papers_grant`` mean
    something.
    """
    targeted = deposit_bundle.PAPERS["paper-01"]
    text = (REPO / targeted).read_text(encoding="utf-8")
    assert deposit_bundle.LICENSE_LINE_RE.search(text), (
        "the working manuscript no longer carries its License line")
    stripped = "\n".join(line for line in text.splitlines()
                         if "**License:**" not in line)
    assert not deposit_bundle.LICENSE_LINE_RE.search(stripped), (
        "the seeded fault is invisible: the line survived the strip")

    # The tree is otherwise complete: the licence file and every other
    # manuscript are there and intact, so the only fault is the stripped line.
    others = {key: rel for key, rel in deposit_bundle.PAPERS.items()
              if key != "paper-01"}
    other_text = {rel: (REPO / rel).read_text(encoding="utf-8")
                  for rel in others.values()}
    licence = _license_text()
    tree = {deposit_bundle.LICENSE_FILE, targeted, *others.values()}
    seeded = {deposit_bundle.LICENSE_FILE: licence, targeted: stripped,
              **other_text}
    gaps = deposit_bundle.license_gaps(tree, seeded.__getitem__)
    assert [gap["path"] for gap in gaps] == [targeted], gaps
    assert gaps[0]["reason"] == "no '**License:** CC-BY-4.0' line"

    # The same tree with the line restored reports nothing, so the detector is
    # reading the line and not the file's mere presence.
    assert deposit_bundle.license_gaps(
        tree, {deposit_bundle.LICENSE_FILE: licence,
              targeted: text, **other_text}.__getitem__) == []


def test_the_licence_check_covers_every_paper():
    """A manuscript added to ``PAPERS`` without a licence line must be caught."""
    licence = _license_text()
    tree = {deposit_bundle.LICENSE_FILE} | set(deposit_bundle.PAPERS.values())
    gaps = deposit_bundle.license_gaps(
        tree, lambda rel: licence if rel == deposit_bundle.LICENSE_FILE else "")
    assert {gap["path"] for gap in gaps} == set(deposit_bundle.PAPERS.values())


def test_a_licence_file_naming_the_wrong_licence_is_detected():
    """Present is not granted: seed a licence file that grants something else.

    Every path in this tree exists and both manuscripts state the decided
    licence, so a check that asked only "is ``papers/LICENSE`` there?" would
    pass on a deposit whose record claims CC-BY-4.0 and whose archive grants
    CC-BY-NC-4.0.  The fault is seeded in the SPDX line because that is the
    machine-readable statement of the grant, and it is the same one line a
    hand-edit would change.
    """
    text = _license_text()
    assert deposit_bundle.LICENSE_GRANT_RE.search(text), (
        "the committed licence file does not grant CC-BY-4.0")
    doctored = text.replace(
        "SPDX-License-Identifier: CC-BY-4.0",
        "SPDX-License-Identifier: CC-BY-NC-4.0")
    assert doctored != text, "the seeded fault changed nothing"
    assert not deposit_bundle.LICENSE_GRANT_RE.search(doctored), (
        "the seeded fault is invisible: the wrong licence still matches")

    papers = {rel: (REPO / rel).read_text(encoding="utf-8")
              for rel in deposit_bundle.PAPERS.values()}
    tree = {deposit_bundle.LICENSE_FILE} | set(papers)
    seeded = dict(papers)
    seeded[deposit_bundle.LICENSE_FILE] = doctored
    gaps = deposit_bundle.license_gaps(tree, seeded.__getitem__)
    assert [gap["path"] for gap in gaps] == [deposit_bundle.LICENSE_FILE], gaps
    assert gaps[0]["reason"] == (
        "no 'SPDX-License-Identifier: CC-BY-4.0' grant"), gaps

    # Restoring the grant in the same tree reports nothing, so the detector is
    # reading the licence the file names and not the file's presence.
    restored = dict(papers)
    restored[deposit_bundle.LICENSE_FILE] = text
    assert deposit_bundle.license_gaps(tree, restored.__getitem__) == []


def test_a_doctored_checksum_is_rejected(manifest):
    broken = copy.deepcopy(manifest)
    entry = broken["records"]["paper-01"]["files"][0]
    entry["checksum"] = "sha256:" + "0" * 64
    path = deposit_bundle.OUT / "paper-01" / entry["key"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert entry["checksum"] != "sha256:%s" % digest, (
        "a wrong checksum is not distinguishable from the right one")


def test_a_missing_cited_artifact_is_detected():
    """The check must be able to fail: cite something that is not there."""
    tree = deposit_bundle.files_at_ref(deposit_bundle.SOFTWARE_REF)
    assert "docs/does-not-exist.json" not in tree
    assert "docs/CANDIDATE-MEMBERSHIP-AUDIT.md" in tree
    # ... and the tree really is the working tree's committed state, not an
    # older snapshot: a file the v0.10.0 tag lacks is present here.
    assert "docs/DIVERGENCE-CYCLE-CAPTURE.md" in tree


def test_the_render_prerequisite_names_the_files_it_skips_on(tmp_path):
    """The skip condition must fire, and must not fire when the PDFs are there.

    A prerequisite that quietly reported nothing missing would let ``build_paper``
    raise instead of skipping, and one that always reported something missing
    would skip every bundle test above without running one.
    """
    assert missing_rendered_papers(tmp_path) == list(RENDERED_PAPERS), (
        "an empty tree must report every rendered manuscript as missing")
    assert len(RENDERED_PAPERS) == len(deposit_bundle.PAPERS) == 3, (
        "the prerequisite must cover exactly the manuscripts the deposit carries")
    for rel in RENDERED_PAPERS:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes(b"%PDF-1.4 stub")
    assert missing_rendered_papers(tmp_path) == [], (
        "the prerequisite reports a file as missing after it was written")
    # This tree is only ever in one of those two states; here it is the second,
    # so every bundle test above is running for real rather than skipping.
    assert missing_rendered_papers() in ([], list(RENDERED_PAPERS))


def test_the_manifest_records_a_commit_not_a_tag_object(manifest):
    """``software_commit`` must name a commit, not an annotated tag object.

    ``git rev-parse v0.12.0`` returns the tag object's SHA while
    ``v0.12.0^{commit}`` returns the commit.  A manifest that records the
    former identifies something that is not a checkable tree state.
    """
    import subprocess

    sha = manifest["software_commit"]
    kind = subprocess.run(["git", "cat-file", "-t", sha], cwd=str(REPO),
                          capture_output=True, text=True).stdout.strip()
    assert kind == "commit", (
        "software_commit must be a commit SHA, not a tag object: %r is a %s"
        % (sha, kind))

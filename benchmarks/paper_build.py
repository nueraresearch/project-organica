"""One command from a fresh workspace to a verified deposit bundle.

    python -m benchmarks.paper_build          # toolchain, PDFs, five bundles
    python -m benchmarks.paper_build --check  # exit 1 if anything is missing

The order is fixed by what each step consumes:

1. **the toolchain** (``paper_toolchain.ensure``) -- nothing can be rendered
   before pandoc and pdfLaTeX exist, and on a restored workspace neither does;
2. **every manuscript in ``render_papers.PAPERS``** (``render_papers.render``) --
   the paper bundles copy the PDFs, so the PDFs must exist first;
3. **the five bundles** (``deposit_bundle``) -- the manifest checksums files,
   so the files must already be on disk when it runs.

Nothing here writes into the tracked tree: the PDFs go to ``papers/build/`` and
the bundles to ``.scratch/deposit/``, both gitignored.  A workspace restore
removes both, which is why this is one command rather than a sequence of shell
steps someone has to remember, and why the toolchain it installs lives outside
the repository.

``--check`` does not rebuild.  It verifies the toolchain resolves, both PDFs are
present, every file the manifest lists still has the checksum the manifest
records, and the manifest's cited-artifact check is clean -- so a bundle that
has drifted from its own manifest fails rather than looking finished.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

try:
    from benchmarks import deposit_bundle, paper_toolchain, render_papers
except ImportError:  # run as a script from the repository root
    import deposit_bundle  # type: ignore
    import paper_toolchain  # type: ignore
    import render_papers  # type: ignore


def build(root: Path | None = None, fetcher=None) -> dict:
    """Toolchain, PDFs, four bundles, manifest.  Returns the manifest."""
    pandoc, pdflatex = paper_toolchain.ensure(root, fetcher=fetcher)
    paper_toolchain.activate(root)
    print("toolchain: pandoc  %s" % pandoc)
    print("toolchain: pdflatex %s" % pdflatex)

    for rel in render_papers.PAPERS:
        render_papers.render(rel, pandoc, pdflatex)

    if deposit_bundle.OUT.exists():
        shutil.rmtree(deposit_bundle.OUT)
    ref = deposit_bundle.SOFTWARE_REF
    bundles = {
        "software": deposit_bundle.build_software(ref),
        "paper-01": deposit_bundle.build_paper("paper-01"),
        "paper-02": deposit_bundle.build_paper("paper-02"),
        "paper-07": deposit_bundle.build_paper("paper-07"),
        deposit_bundle.REPRODUCTION: deposit_bundle.build_reproduction(),
    }
    manifest = deposit_bundle.write_manifests(ref, bundles)

    print("bundles : %s" % ", ".join(sorted(bundles)))
    print("manifest: %s" % (deposit_bundle.OUT / "MANIFEST.json"))
    print("records : %d, files: %d"
          % (len(manifest["records"]),
             sum(len(record["files"]) for record in manifest["records"].values())))
    if manifest["cited_artifact_missing"]:
        raise SystemExit(
            "the %s tree does not carry %d cited artifact(s): %s"
            % (ref, len(manifest["cited_artifact_missing"]),
               ", ".join(item["artifact"]
                         for item in manifest["cited_artifact_missing"])))
    return manifest


def problems(root: Path | None = None, out: Path | None = None,
             pdf_dir: Path | None = None) -> list[str]:
    """Everything wrong with the built deposit, as lines; empty means current."""
    out = Path(out or deposit_bundle.OUT)
    pdf_dir = Path(pdf_dir or render_papers.OUT)
    found = list(paper_toolchain.missing(root))

    for rel in render_papers.PAPERS:
        pdf = pdf_dir / (Path(rel).stem + ".pdf")
        if not pdf.is_file():
            found.append("PDF missing: %s" % pdf)

    manifest_path = out / "MANIFEST.json"
    if not manifest_path.is_file():
        found.append("manifest missing: %s" % manifest_path)
        return found
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for record_name, record in sorted(manifest.get("records", {}).items()):
        for entry in record.get("files", []):
            path = out / record_name / entry["key"]
            if not path.is_file():
                found.append("bundle file missing: %s" % path)
                continue
            expected = entry["checksum"].split(":", 1)[-1]
            if deposit_bundle.sha256(path) != expected:
                found.append("checksum no longer matches the manifest: %s"
                             % path)
    for item in manifest.get("cited_artifact_missing", []):
        found.append("cited artifact absent from the software record: %s"
                     % item["artifact"])
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify the existing build; do not rebuild")
    parser.add_argument("--prefix", default=None,
                        help="toolchain prefix; default $ORGANICA_PAPER_TOOLS")
    args = parser.parse_args(argv)

    root = Path(args.prefix).expanduser() if args.prefix else None
    if args.check:
        found = problems(root)
        if found:
            for line in found:
                print("problem: %s" % line)
            print("fix: python -m benchmarks.paper_build")
            return 1
        print("deposit bundle is current: every recorded checksum matches")
        return 0

    build(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())

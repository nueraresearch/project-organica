"""Rebuild the manuscripts and the deposit bundle from scratch and check that
the rebuilt PDFs match the hashes committed in ``docs/paper_pdf_hashes.json``.

    python -m benchmarks.reproducibility_check           # clean, rebuild, verify
    python -m benchmarks.reproducibility_check --check    # verify current PDFs only
    python -m benchmarks.reproducibility_check --clean    # remove build outputs first

The point of this module is the thing ``paper_build --check`` cannot say: that
check compares a rebuilt tree against *itself*, so a poisoned cache, a
different TeX installation or a stale build output can pass it.  This one
compares against hashes that were committed when the PDFs were verified, and
optionally removes every build output and the build log before rebuilding, so
nothing from a previous run can hide a drift.

Nothing here publishes or uploads anything.  The toolchain is installed by
``benchmarks.paper_toolchain`` from its pinned, checksummed archives; if it is
already present it is reused, and ``--force-toolchain`` reinstalls it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

try:
    from benchmarks import paper_build, paper_toolchain
except ImportError:  # run as a script from the repository root
    import paper_build  # type: ignore
    import paper_toolchain  # type: ignore

REPO = Path(__file__).resolve().parent.parent
EXPECTED = REPO / "docs" / "paper_pdf_hashes.json"
BUILD_DIR = REPO / "papers" / "build"
DEPOSIT_DIR = REPO / ".scratch" / "deposit"
PAPER_BUILD_LOG = REPO / ".scratch" / "paper-build"


def load_expected(path: Path = EXPECTED) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def clean_outputs(build_dir=None, deposit_dir=None, log_dir=None) -> list[str]:
    """Remove every build artifact a previous run could have left behind.

    The three directories default to the module's real locations, but tests (and
    callers that want an isolated run) can override them so a clean does not
    wipe a build someone else is using.
    """
    build_dir = Path(build_dir) if build_dir is not None else BUILD_DIR
    deposit_dir = Path(deposit_dir) if deposit_dir is not None else DEPOSIT_DIR
    log_dir = Path(log_dir) if log_dir is not None else PAPER_BUILD_LOG
    actions: list[str] = []
    if build_dir.exists():
        for pdf in build_dir.glob("*.pdf"):
            pdf.unlink()
            try:
                actions.append("removed %s" % pdf.relative_to(REPO))
            except ValueError:
                actions.append("removed %s" % pdf)
    if deposit_dir.exists():
        shutil.rmtree(deposit_dir)
        try:
            actions.append("removed %s" % deposit_dir.relative_to(REPO))
        except ValueError:
            actions.append("removed %s" % deposit_dir)
    if log_dir.exists():
        shutil.rmtree(log_dir)
        try:
            actions.append("removed %s" % log_dir.relative_to(REPO))
        except ValueError:
            actions.append("removed %s" % log_dir)
    return actions


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_pdfs(expected: dict) -> list[str]:
    """Compare the PDFs on disk against the committed hashes."""
    problems: list[str] = []
    for entry in expected.get("papers", []):
        path = REPO / entry["path"]
        if not path.is_file():
            problems.append("PDF missing: %s" % entry["path"])
            continue
        actual = sha256(path)
        if actual != entry["sha256"]:
            problems.append(
                "PDF hash differs from the committed value: %s "
                "(expected %s, found %s)" % (entry["path"], entry["sha256"], actual))
        if path.stat().st_size != entry["bytes"]:
            problems.append(
                "PDF size differs from the committed value: %s "
                "(expected %d, found %d)" % (entry["path"], entry["bytes"],
                                             path.stat().st_size))
    return problems


def problems(check_toolchain: bool = True) -> list[str]:
    found: list[str] = []
    if check_toolchain:
        found.extend(paper_toolchain.missing())
    try:
        expected = load_expected()
    except (OSError, json.JSONDecodeError) as exc:
        found.append("cannot read %s: %s" % (EXPECTED, exc))
        return found
    found.extend(check_pdfs(expected))
    # The deposit manifest must also be current against the rebuilt tree.
    found.extend(paper_build.problems())
    return found


def rebuild(force_toolchain: bool = False, clean: bool = True) -> dict:
    if clean:
        for action in clean_outputs():
            print(action)
    if force_toolchain:
        prefix = Path(tempfile.mkdtemp(prefix="organica-paper-tools-"))
        print("toolchain prefix: %s" % prefix)
        paper_toolchain.install(prefix, force=True)
        os.environ_prev = None
    else:
        prefix = None
    # Ensure the pinned toolchain is present (installs only what is absent).
    pandoc, pdflatex = paper_toolchain.ensure(prefix)
    paper_toolchain.activate(prefix)
    print("toolchain: pandoc  %s" % pandoc)
    print("toolchain: pdflatex %s" % pdflatex)

    manifest = paper_build.build(root=prefix)
    found = check_pdfs(load_expected())
    if found:
        for line in found:
            print("FAIL: %s" % line)
        raise SystemExit(1)
    print("reproducibility: all %d rebuilt PDFs match the committed hashes"
          % len(load_expected().get("papers", [])))
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify the current PDFs and deposit; do not rebuild")
    parser.add_argument("--clean", action="store_true", default=True,
                        help="remove build outputs before rebuilding (default)")
    parser.add_argument("--no-clean", dest="clean", action="store_false",
                        help="keep existing build outputs")
    parser.add_argument("--force-toolchain", action="store_true",
                        help="reinstall the pinned toolchain into a fresh prefix")
    parser.add_argument("--prefix", default=None,
                        help="toolchain prefix; default $ORGANICA_PAPER_TOOLS")
    args = parser.parse_args(argv)

    if args.check:
        found = problems()
        if found:
            for line in found:
                print("problem: %s" % line)
            print("fix: python -m benchmarks.reproducibility_check")
            return 1
        print("reproducibility check passed: every PDF matches its committed hash")
        return 0

    root = Path(args.prefix).expanduser() if args.prefix else None
    try:
        rebuild(force_toolchain=args.force_toolchain, clean=args.clean)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

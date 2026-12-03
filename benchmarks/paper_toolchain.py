"""Install the pinned paper build toolchain without root.

``pandoc`` and ``pdfLaTeX`` are not part of this repository, and the machine a
workspace restore lands on is not the machine that built the deposited PDFs.
This module re-creates both from pinned, checksummed archives, so a fresh
workspace can rebuild the papers with one command instead of a manual install.

The prefix is ``$ORGANICA_PAPER_TOOLS``, else ``~/.cache/organica-paper-tools``
-- deliberately outside the repository.  ``.scratch/`` is disposable and is
discarded by a workspace restore, so a toolchain stored there would be lost by
the same restore that removes the build output, which is exactly the
irreproducibility this module exists to remove.

    python -m benchmarks.paper_toolchain --check      # exit 1 and name what is absent
    python -m benchmarks.paper_toolchain --install    # download, verify, unpack
    python -m benchmarks.paper_toolchain --print-env  # a PATH assignment for a shell

Both archives are Linux x86_64, which is what this project's builds run on.  On
another platform the pinned binary cannot run, and ``--check`` says so instead
of downloading it: install pandoc and a TeX distribution yourself and put them
on ``PATH``, or point ``$ORGANICA_PAPER_TOOLS`` at an existing prefix.

Nothing here writes into the repository, and the PDFs' checksums are recorded
by ``benchmarks/deposit_bundle.py``, not by this module: a toolchain is an
input to the build, not part of the deposit.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

#: The pinned tools.  A version bump must change the URL and the checksum
#: together; ``tests/test_paper_toolchain.py`` asserts the URL carries the
#: version, so a half-done bump cannot pass.
PANDOC = {
    "name": "pandoc",
    "version": "3.14",
    "url": ("https://github.com/jgm/pandoc/releases/download/3.14/"
            "pandoc-3.14-linux-amd64.tar.gz"),
    "sha256": "c5f4720cdefb3f7bdc5d07202ef579feef0d1370773c873804dd8fdaa8c4f1b8",
}

TINYTEX = {
    "name": "tinytex",
    "version": "2026.12",
    "url": ("https://github.com/rstudio/tinytex-releases/releases/download/"
            "v2026.12/TinyTeX-1-linux-x86_64-v2026.12.tar.xz"),
    "sha256": "9de970c52b87b7287eca8158e27d9d857e21e5a8ac1cc9fa35efa20e894a1ca4",
}

PINS = (PANDOC, TINYTEX)

#: TinyTeX 1 ships these; the two below it does not, and they are installed
#: after unpacking so the template compiles without a manual ``tlmgr`` call.
#: ``caption`` is the template's caption styling and ``microtype`` is its
#: expansion/ligature handling -- the PDF text extraction depends on it.
TLMGR_PACKAGES = ("caption", "microtype")

#: What the template loads, checked after installation so a missing style is a
#: named failure at setup time rather than a LaTeX error halfway through a build.
REQUIRED_FILES = (
    "lmodern.sty", "microtype.sty", "booktabs.sty", "caption.sty",
    "float.sty", "fancyvrb.sty", "geometry.sty", "hyperref.sty",
    "amsmath.sty", "longtable.sty", "array.sty", "calc.sty",
    "glyphtounicode.tex",
)

#: The TeX binary directory inside the TinyTeX archive.
TEX_BIN = Path("tinytex") / "bin" / "x86_64-linux"


def prefix() -> Path:
    """Where the toolchain lives: the env override, else the user's cache."""
    override = os.environ.get("ORGANICA_PAPER_TOOLS")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".cache" / "organica-paper-tools"


def pandoc_bin(root: Path | None = None) -> Path:
    return Path(root or prefix()) / "pandoc" / "bin" / "pandoc"


def latex_bin(root: Path | None = None) -> Path:
    return Path(root or prefix()) / TEX_BIN / "pdflatex"


def tex_bin_dir(root: Path | None = None) -> Path:
    return Path(root or prefix()) / TEX_BIN


def installed(root: Path | None = None) -> bool:
    """True when both binaries exist and every required style resolves."""
    root = Path(root or prefix())
    if not pandoc_bin(root).is_file() or not latex_bin(root).is_file():
        return False
    return not _absent_styles(root)


def missing(root: Path | None = None) -> list[str]:
    """A line per absent piece, naming the path and the fix.

    Empty means the toolchain is usable.  The styles are checked through
    ``kpsewhich`` only when pdfLaTeX is present, because the answer is a
    property of the installed TeX tree, not of a guessed file layout.
    """
    root = Path(root or prefix())
    out: list[str] = []
    if not pandoc_bin(root).is_file():
        out.append("pandoc %s: %s" % (PANDOC["version"], pandoc_bin(root)))
    if not latex_bin(root).is_file():
        out.append("pdfLaTeX (TinyTeX %s): %s"
                   % (TINYTEX["version"], latex_bin(root)))
        return out
    absent = _absent_styles(root)
    for name in absent:
        out.append("LaTeX style %s (run: tlmgr install %s)"
                   % (name, " ".join(TLMGR_PACKAGES)))
    return out


def _absent_styles(root: Path) -> list[str]:
    kpsewhich = tex_bin_dir(root) / "kpsewhich"
    if not kpsewhich.is_file():
        return list(REQUIRED_FILES)
    absent: list[str] = []
    for name in REQUIRED_FILES:
        proc = subprocess.run([str(kpsewhich), name], capture_output=True,
                              text=True, errors="replace")
        if proc.returncode != 0 or not proc.stdout.strip():
            absent.append(name)
    return absent


def find_tools(root: Path | None = None) -> tuple[str | None, str | None]:
    """``(pandoc, pdflatex)`` from the prefix, else from ``PATH``."""
    root = Path(root or prefix())
    pandoc = pandoc_bin(root)
    latex = latex_bin(root)
    found_pandoc = str(pandoc) if pandoc.is_file() else shutil.which("pandoc")
    found_latex = str(latex) if latex.is_file() else shutil.which("pdflatex")
    return found_pandoc, found_latex


def activate(root: Path | None = None) -> dict[str, str]:
    """Put the toolchain first on this process's ``PATH`` and return the env.

    The deposit bundle records the tool versions it was built with by asking
    ``shutil.which``, so a build that found pandoc through the prefix but never
    touched ``PATH`` would record ``not present`` for a tool it just used.
    """
    root = Path(root or prefix())
    env = dict(os.environ)
    parts = [str(tex_bin_dir(root)), str(pandoc_bin(root).parent)]
    existing = env.get("PATH", "")
    env["PATH"] = os.pathsep.join(parts + ([existing] if existing else []))
    os.environ["PATH"] = env["PATH"]
    return env


def _download(url: str, dest: Path, expected: str, fetcher=None) -> None:
    """Stream ``url`` to ``dest``, hashing as it goes, and verify the pin."""
    open_url = fetcher or urllib.request.urlopen
    h = hashlib.sha256()
    with open_url(url) as response, open(dest, "wb") as out:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
            out.write(chunk)
    actual = h.hexdigest()
    if actual != expected:
        dest.unlink(missing_ok=True)
        raise SystemExit(
            "%s did not match its pin\nexpected %s\nfound    %s\n"
            "Refusing to unpack an archive that is not the one this build was "
            "verified against." % (url, expected, actual))


def _extract_stripped(archive: Path, dest: Path) -> None:
    """Unpack an archive whose contents sit under one top-level directory.

    Both pinned archives have that shape (``pandoc-3.14/``, ``TinyTeX/``), and
    the build expects ``dest/bin/pandoc`` rather than
    ``dest/pandoc-3.14/bin/pandoc``.
    """
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(dest.parent)) as tmp:
        staging = Path(tmp)
        with tarfile.open(archive) as tar:
            try:
                tar.extractall(staging, filter="data")
            except TypeError:  # Python without extraction filters
                tar.extractall(staging)
        top = [entry for entry in staging.iterdir()]
        if len(top) != 1 or not top[0].is_dir():
            raise SystemExit("unexpected archive layout in %s: %s"
                             % (archive.name, [p.name for p in top]))
        for entry in top[0].iterdir():
            shutil.move(str(entry), str(dest / entry.name))


def _install_tex_packages(root: Path) -> None:
    """Install the styles TinyTeX 1 does not carry, then verify all of them."""
    absent = set(_absent_styles(root))
    if not absent:
        return
    tlmgr = tex_bin_dir(root) / "tlmgr"
    if not tlmgr.is_file():
        raise SystemExit("the TinyTeX archive has no tlmgr at %s" % tlmgr)
    needed = [name for name in TLMGR_PACKAGES
              if ("%s.sty" % name) in absent] or list(TLMGR_PACKAGES)
    env = activate(root)
    for package in needed:
        proc = subprocess.run([str(tlmgr), "install", package],
                              capture_output=True, text=True, errors="replace",
                              env=env, timeout=600)
        if proc.returncode != 0:
            # tlmgr exits non-zero for "already present" on some releases, so
            # the styles themselves are the test, not the exit code.
            print("tlmgr %s: exit %d" % (package, proc.returncode))


def install(root: Path | None = None, force: bool = False,
            fetcher=None) -> list[str]:
    """Download, verify and unpack both pins.  Returns one line per action.

    ``fetcher`` exists so the tests can drive this without the network: it is
    called as ``fetcher(url)`` and must return a readable byte stream.
    """
    root = Path(root or prefix())
    root.mkdir(parents=True, exist_ok=True)
    actions: list[str] = []
    for pin in PINS:
        target = root / pin["name"]
        if target.exists() and not force:
            actions.append("kept %s %s at %s"
                           % (pin["name"], pin["version"], target))
            continue
        if target.exists():
            shutil.rmtree(target)
        with tempfile.TemporaryDirectory(dir=str(root)) as tmp:
            archive = Path(tmp) / "archive"
            print("downloading %s %s" % (pin["name"], pin["version"]))
            _download(pin["url"], archive, pin["sha256"], fetcher=fetcher)
            _extract_stripped(archive, target)
        if pin["name"] == "pandoc":
            pandoc_bin(root).chmod(0o755)
        actions.append("installed %s %s at %s"
                       % (pin["name"], pin["version"], target))

    _install_tex_packages(root)

    absent = _absent_styles(root)
    if absent:
        raise SystemExit(
            "the toolchain is unpacked but these styles are still missing: %s\n"
            "They are installed by `tlmgr install %s`; if that failed, this "
            "machine cannot reach a TeX package repository and the build needs "
            "a TeX distribution installed by hand."
            % (", ".join(absent), " ".join(TLMGR_PACKAGES)))

    actions.append("ready: pandoc %s, TinyTeX %s, styles verified"
                   % (PANDOC["version"], TINYTEX["version"]))
    return actions


def ensure(root: Path | None = None, fetcher=None) -> tuple[str, str]:
    """Install only what is absent, then return the two binary paths."""
    root = Path(root or prefix())
    if not installed(root) or missing(root):
        install(root, fetcher=fetcher)
    pandoc, latex = find_tools(root)
    if not pandoc or not latex:
        raise SystemExit("the toolchain was installed but is not resolvable")
    return pandoc, latex


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true",
                       help="report what is missing; exit 1 if anything is")
    group.add_argument("--install", action="store_true",
                       help="download, verify and unpack the pinned tools")
    group.add_argument("--print-env", action="store_true",
                       help="print a PATH assignment for this shell")
    parser.add_argument("--prefix", default=None,
                        help="override $ORGANICA_PAPER_TOOLS for this run")
    args = parser.parse_args(argv)

    root = Path(args.prefix).expanduser() if args.prefix else prefix()
    if args.print_env:
        print('export PATH="%s:%s:$PATH"'
              % (tex_bin_dir(root), pandoc_bin(root).parent))
        return 0

    if args.install:
        for line in install(root):
            print(line)

    problems = missing(root)
    if problems:
        print("toolchain prefix: %s" % root)
        for problem in problems:
            print("missing: %s" % problem)
        if platform.system() != "Linux" or platform.machine() not in (
                "x86_64", "AMD64"):
            print("the pinned archives are Linux x86_64; on %s %s install "
                  "pandoc and a TeX distribution yourself and put them on PATH"
                  % (platform.system(), platform.machine()))
        elif not args.install:
            print("fix: python -m benchmarks.paper_toolchain --install")
        return 1

    pandoc, latex = find_tools(root)
    print("toolchain: pandoc %s, pdfLaTeX at %s" % (pandoc, latex))
    return 0


if __name__ == "__main__":
    sys.exit(main())

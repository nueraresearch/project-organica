# Reproducing Papers 01, 02 and 07

Written by `python benchmarks/deposit_bundle.py` on 2026-12-04.  Every value
below is substituted from the build; none of it is typed by hand.

This bundle is the reviewer's way in.  It names the exact state the
manuscripts were built from, the environment they were built in, the
commands that rebuild them, and the PDFs themselves, so a claim can be
checked without running a campaign.

## The archived state

| field | value |
|---|---|
| version | 0.16.0 |
| commit | `fadece48145a79ee8f74368fb86c35b25b1b4950` |
| archive | `project-organica-v0.16.0.tar.gz` |

The archive is the software record.  A version string does not check out
and a commit does, so this bundle names the commit:

```
git clone https://github.com/nueraresearch/project-organica.git
cd project-organica
git checkout fadece48145a79ee8f74368fb86c35b25b1b4950
```

## Build environment

These are the versions on the machine that built this bundle, not a
requirement: any pdfLaTeX with the packages below should do.

| tool | version |
|---|---|
| Python | 3.12.3 |
| platform | Linux-7.0.0-38-generic-x86_64-with-glibc2.39 |
| pandoc | not present |
| pdfLaTeX | pdfTeX 3.141592653-2.6-1.40.29 (TeX Live 2026) |

The project itself is standard library only: Python and the two
typesetting tools are the whole requirement.  `pytest` is needed for the
test suite and nothing else.  The LaTeX packages the template loads are
`booktabs`, `longtable`, `array`, `calc`, `fancyvrb`, `pdflscape`,
`caption`, `lm`, `microtype` and — for the Unicode map — `glyphtounicode`.

## Commands, in order

```bash
python benchmarks/figure_papers.py       # papers' figures, from the
                                         # committed artifacts
python benchmarks/svg_to_pdf.py --all    # SVG -> vector PDF
python benchmarks/render_papers.py       # both manuscripts to PDF
python benchmarks/deposit_bundle.py      # these bundles and checksums
python -m pytest tests -q                # the checks
```

Figures are drawn from committed artifacts, not from a new run: the
engine is frozen and re-running a campaign would produce different
seeds, not the same paper.  `tests/test_paper_numbers.py` and
`tests/test_readout_tables.py` re-derive every number the manuscripts
quote from the artifacts, and fail on drift.

## Expected results

| paper | pages | bytes | sha256 |
|---|---|---|---|
| paper-01 | 26 | 373429 | `150ba7b391e9843b2debf3e6afde9041d391e1ad989a40371476ce3910703872` |
| paper-02 | 16 | 412300 | `f2c410cb7b83004fa22c0e1fd07d5c7f2671ac83d839455bf1db56e2e3bf85f8` |
| paper-07 | 9 | 295965 | `eee9cf12444aba16938191dc7d748b825857a53fd7fc9fe711eecbfc56c666e2` |

A rebuilt PDF that differs in bytes from the checksums above is not
necessarily wrong: pdfLaTeX embeds a build timestamp, so byte equality
holds only within the same day and the same tool chain.  The checks that
travel with the source are the ones that matter: the page count, the zero
errors and overfull boxes in the log, and the extracted text matching the
manuscript.

## What this bundle does not reproduce

The experiments.  Every number in each manuscript comes from a record
that was committed when it was measured, and the engine that produced it
is frozen at `v0.9.0`; re-running a campaign would test the engine again,
not rebuild these papers.  The reproducibility offered here is that of
the *reading and checking* path: the numbers trace to artifacts, the
artifacts are in the software record, and the PDFs are built from the
manuscripts by the commands above.

Nor does it upload itself.  A Zenodo deposit mints a public DOI and is
the owner's action; see `docs/ZENODO-DEPOSIT.md`.

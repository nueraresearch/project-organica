"""Stage B's resolution-rule preflight, run before the 0.16.0 record is signed.

The protocol carries two measurement criteria for the predictor. The second one is
`eligibility.resolution_rule`: confirmed onset must vary *inside* a configuration, with
a within-configuration SD of at least `stage_b_measurement_criteria.min_sd_cycles`
(3.0 cycles), reported with the IQR, range and distinct-value count. It was calibrated
on the 0.9.x design records, where every claimed configuration passed.

This module asks that question of the **0.16.0 build** before any seed is allocated. It
reads the design-block cells -- four configurations x the consumed design seeds -- that
`stage_b_runner --cell` wrote on the shipped build, and it runs no engine itself. The
distribution function and the 3.0-cycle bar are imported from the construct record rather
than restated, so the preflight applies the protocol's rule and not a conveniently
different one.

The block is two bands of three seeds. Band 1 is Phase L's consumed block, which the
first run of this preflight reported on 2026-11-29. Band 2 was reserved on 2026-12-03,
before anything was signed, to ask whether band 1's 0.47-1.25-cycle spread is the
build's or three particular seeds': the pooled figure is `by_configuration`, the split is
`by_band_comparison`, and neither is a prediction of the confirmatory block.

The block's own integrity is checked before anything is read: the two bands must be
disjoint and every design seed must lie outside the Stage B block and its spares
(`design_seed_problems`, the runner's own rule). The runner treats any seed in
`DESIGN_SEEDS` as smoke before it consults the block, so a mistyped band seed would be
spent rather than exercised; this is the check that stops it, and it fails closed.

It refuses to report on fewer than the full block -- four configurations x every design
seed: a preflight over a subset would present it as if it were the design block, which is
the defect this module exists to avoid.

    ./.venv/bin/python -m benchmarks.stage_b_resolution_preflight
    ./.venv/bin/python -m benchmarks.stage_b_resolution_preflight --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks import engine_stamp  # noqa: E402
from benchmarks.di_transition_construct import (  # noqa: E402
    MIN_DEFINED_SHARE, MIN_SD_CYCLES, _onset_distribution,
)
from benchmarks.stage_b_protocol import CLAIMED  # noqa: E402
from benchmarks.stage_b_runner import (  # noqa: E402
    CACHE, cell_path as runner_cell_path, design_seed_problems,
)
from benchmarks.stage_b_stream_withholding import (  # noqa: E402
    DESIGN_BAND_1, DESIGN_BANDS, DESIGN_SEEDS,
)

OUT = ROOT / "docs" / "stage_b_resolution_preflight.json"
PROTOCOL = ROOT / "docs" / "stage_b_protocol.json"
PRIOR_BLOCK = ROOT / "docs" / "stage_b_runner.json"
CONSTRUCT = ROOT / "docs" / "di_transition_construct.json"
STAMP_FIELDS = ("engine_version", "engine_commit", "engine_sha256", "runner")
BANDS = DESIGN_BANDS

#: The dated correction of the stamp's commit field, added 2026-12-10. `engine_commit`
#: is `engine_stamp.pinned_commit()` -- the pin's `head_at_pin`, the commit checked out
#: when the pin was taken -- and a checkout label is not the commit that holds the
#: hashed bytes. The 0.16.0 pin was taken on 716da31 with the 0.16.0 bytes in the
#: working tree, and 3e2412f committed those bytes. Verified 2026-12-10: the 14 hashes
#: in `docs/engine_pin.json` at 3e2412f match that tree file by file, and the 716da31
#: tree digests differently. Nothing in the artifact is re-measured or re-stamped by
#: this note; it reads a field that was already there.
NOTE_DATE = "2026-12-10"
STAMP_PROVENANCE = {
    "dated": NOTE_DATE,
    "field": "engine_commit",
    "recorded": "716da31be3f304715c3ecbd4063dcac44abb54e1",
    "what_the_field_means":
        "the commit checked out when the 0.16.0 pin was taken (docs/engine_pin.json "
        "-> head_at_pin), not the commit that first holds the hashed bytes. "
        "engine_stamp.pinned_commit() copies that field.",
    "where_the_bytes_are":
        "the 14 module hashes recorded in docs/engine_pin.json at 3e2412f (version "
        "0.16.0, pinned 2026-11-20). Each of the 14 matches the organica/ file at "
        "3e2412f, and the digest over that file map is bytes_digest.",
    "why_the_label_differs":
        "the 0.16.0 bytes were in the working tree when the pin was taken on 716da31 "
        "and were committed in 3e2412f, so 716da31's own tree declares 0.15.0 and "
        "carries the pre-0.16.0 sleep_extraction.py (its map digests to "
        "head_tree_digest). 3e2412f's parent is 0.15.0, so 3e2412f is the first "
        "commit with these bytes.",
    "bytes_digest":
        "25843ded68f50e90ad04bd80df4ade86f57d31eb7ed61ef77d6d7f4fedfe4236",
    "first_commit_with_these_bytes":
        "3e2412f98663dab4765c4660f6df38bdbb5acac3",
    "head_tree_digest":
        "d4eeefcfabe6a947db7715d3c50b1053d6a4fa4f0eccfa8ad622dbfe13540711",
    "not_changed":
        "engine_version, engine_commit, engine_sha256 and every cell, onset and "
        "figure in this artifact are left as measured. This note corrects the "
        "reading of the commit field, not a measurement, and the artifact is not "
        "regenerated on another build.",
    "evidence": [
        "git show 3e2412f:docs/engine_pin.json",
        "git rev-parse 3e2412f:organica/sleep_extraction.py",
        "git show 716da31:organica/sleep_extraction.py",
        "sha256 over json.dumps(pin['files'], sort_keys=True, separators=(',', ':'))",
    ],
}


def provenance_problems(record: dict) -> list[str]:
    """The stamp-provenance note must exist and must name the artifact's own bytes."""
    note = record.get("stamp_provenance") or {}
    if not note:
        return ["no stamp_provenance note: the commit field's meaning is unrecorded"]
    out: list[str] = []
    if note.get("bytes_digest") != record.get("engine_sha256"):
        out.append("stamp_provenance.bytes_digest does not name the artifact's "
                   "engine_sha256: the note and the stamp describe different bytes")
    if note.get("dated") != NOTE_DATE:
        out.append(f"stamp_provenance carries no dated correction ({NOTE_DATE})")
    if not note.get("first_commit_with_these_bytes"):
        out.append("stamp_provenance names no commit that holds the bytes")
    return out


def required_cells() -> list[tuple[str, int]]:
    return [(label, seed) for label in CLAIMED for seed in DESIGN_SEEDS]


def load_design_cells(cache: Path | str = CACHE) -> list[dict]:
    """The twelve cells, or a refusal that names the ones missing.

    The path comes from the runner's own `cell_path`, so this module cannot drift from
    the naming the cells were written under; `cache` is a parameter so a control can
    point the refusal at a directory that holds fewer than twelve.
    """
    cells, missing = [], []
    for label, seed in required_cells():
        path = Path(cache) / runner_cell_path(label, seed).name
        if not path.exists():
            missing.append(f"{label}:{seed}")
            continue
        cell = json.loads(path.read_text(encoding="utf-8"))
        cells.append({
            "configuration": label,
            "seed": seed,
            "onset": cell.get("onset"),
            "censored": bool(cell.get("censored")),
            "eligible": cell.get("eligible"),
            "horizon": cell.get("horizon"),
        })
    if missing:
        raise SystemExit(
            "the resolution-rule preflight is defined on every design-block cell "
            f"({len(required_cells())}); {len(missing)} are missing "
            f"({', '.join(missing)}). Run "
            "`python -m benchmarks.stage_b_runner --cell CONFIG:SEED` for each; a "
            "preflight on fewer cells would report a subset as the design block.")
    return cells


def by_configuration(cells: list[dict], worlds_per_configuration: int) -> dict:
    """The protocol's rule, per configuration, from the cells' own onsets."""
    out: dict[str, dict] = {}
    for label in CLAIMED:
        rows = [c for c in cells if c["configuration"] == label]
        onsets = [c["onset"] for c in rows if c["onset"] is not None]
        dist = _onset_distribution(onsets)
        defined_share = len(onsets) / len(rows) if rows else 0.0
        sd = dist["sd"]
        sd_pass = bool(sd is not None and sd >= MIN_SD_CYCLES)
        out[label] = {
            "cells": len(rows),
            "onset_defined": len(onsets),
            "defined_share": round(defined_share, 6),
            "defined_share_threshold": MIN_DEFINED_SHARE,
            "defined_share_pass": defined_share >= MIN_DEFINED_SHARE,
            "sd_cycles": sd,
            "sd_threshold_cycles": MIN_SD_CYCLES,
            "sd_pass": sd_pass,
            "sd_share_of_the_bar": round(sd / MIN_SD_CYCLES, 4) if sd is not None else None,
            "variance_multiple_needed_for_the_bar": (
                round((MIN_SD_CYCLES / sd) ** 2, 4) if sd else None),
            "iqr_cycles": dist["iqr"],
            "p25_cycles": dist["p25"],
            "p75_cycles": dist["p75"],
            "range_cycles": [dist["min"], dist["max"]],
            "range_span_cycles": (
                (dist["max"] - dist["min"])
                if dist["min"] is not None and dist["max"] is not None else None),
            "distinct_values": dist["distinct"],
            "share_within_3_cycles_of_median":
                dist["share_within_sd_threshold_of_median"],
            "confirmatory_worlds_per_configuration": worlds_per_configuration,
            "pass": bool(defined_share >= MIN_DEFINED_SHARE and sd_pass),
        }
    return out


def by_band_comparison(cells: list[dict]) -> dict:
    """The rule's distribution per design band, beside the pooled figure.

    Band 1 is Phase L's consumed block; band 2 is the reserve added on 2026-12-03.
    Reported apart because the question the reserve exists to answer is whether band 1's
    spread is the build's -- pooling the two answers a different question and hides the
    answer to this one. The bar is the same one; no threshold is read from these cells.
    """
    out: dict[str, dict] = {}
    for label in CLAIMED:
        per_band: dict[str, dict] = {}
        for name, seeds in BANDS:
            rows = [c for c in cells
                    if c["configuration"] == label and c["seed"] in seeds]
            onsets = [c["onset"] for c in rows if c["onset"] is not None]
            dist = _onset_distribution(onsets)
            per_band[name] = {
                "seeds": list(seeds),
                "cells": len(rows),
                "onset_defined": len(onsets),
                "sd_cycles": dist["sd"],
                "iqr_cycles": dist["iqr"],
                "range_cycles": [dist["min"], dist["max"]],
                "distinct_values": dist["distinct"],
                "sd_pass": bool(dist["sd"] is not None
                                and dist["sd"] >= MIN_SD_CYCLES),
            }
        out[label] = per_band
    return out


def criterion_reachability(by_config: dict, worlds: int) -> dict:
    """How far the design spread is from a 180-world SD that clears the bar.

    This is a sampling-error calculation, not a prediction of the confirmatory block.
    Under a normal sample model ``(n-1) s^2 / sigma^2`` is chi-square with ``n-1``
    degrees of freedom, so the realised SD clears 3.0 only when that statistic is at
    least ``(n-1) * 9 / sigma^2``. Two figures are reported: the variance multiple the
    realised spread would have to be, and the multiple by which these twelve cells'
    estimate would have to understate the true SD before the bar came within three
    standard errors of the chi-square mean. Both are arithmetic on the observed design
    SD; neither knows the confirmatory block's realisation.
    """
    df = worlds - 1
    reach = MIN_SD_CYCLES * ((df) / (df + 3.0 * (2.0 * df) ** 0.5)) ** 0.5
    out: dict[str, dict] = {"true_sd_that_puts_the_bar_within_three_standard_errors":
                            round(reach, 4)}
    for label, row in by_config.items():
        sd = row["sd_cycles"]
        out[label] = {
            "chi_square_needed_at_the_design_sd":
                round(df * MIN_SD_CYCLES ** 2 / sd ** 2, 1) if sd else None,
            "chi_square_mean": df,
            "chi_square_sd": round((2 * df) ** 0.5, 2),
            "true_sd_multiple_needed_before_sampling_error_reaches_the_bar":
                round(reach / sd, 2) if sd else None,
        }
    return out


def prior_block_comparator() -> dict:
    """The 0.9.0 block's realised onsets, scored worlds only. A comparator, nothing more."""
    doc = json.loads(PRIOR_BLOCK.read_text(encoding="utf-8"))
    cells = doc.get("cells") or []
    out: dict[str, dict] = {}
    for label in CLAIMED:
        scored = [c for c in cells if c.get("configuration") == label
                  and c.get("eligible") and c.get("outcome") is not None]
        dist = _onset_distribution([c["onset"] for c in scored])
        out[label] = {
            "n": len(scored),
            "sd_cycles": dist["sd"],
            "iqr_cycles": dist["iqr"],
            "range_cycles": [dist["min"], dist["max"]],
            "distinct_values": dist["distinct"],
            "sd_pass_against_the_same_bar": (dist["sd"] or 0.0) >= MIN_SD_CYCLES,
        }
    return out


def design_record_comparator() -> dict:
    """The construct record's own stored evaluation, quoted rather than re-derived."""
    block = json.loads(CONSTRUCT.read_text(encoding="utf-8"))[
        "stage_b_measurement_criteria"]
    return {
        "artifact": "docs/di_transition_construct.json -> stage_b_measurement_criteria",
        "min_sd_cycles": block["min_sd_cycles"],
        "all_pass": block["all_pass"],
        "per_config": {
            label: {"sd_cycles": block["per_config"][label]["sd_cycles"],
                    "iqr_cycles": block["per_config"][label]["iqr_cycles"],
                    "range_cycles": block["per_config"][label]["range_cycles"],
                    "sd_pass": block["per_config"][label]["sd_pass"]}
            for label in CLAIMED
        },
        "note": "the 0.9.x design records that calibrated the criterion: three cells "
                "per configuration on this build are not those records and do not "
                "inherit their spread",
    }


def preflight(cache: Path | str = CACHE) -> dict:
    seed_problems = design_seed_problems(BANDS)
    if seed_problems:
        raise SystemExit(
            "the design block is not a valid smoke block: " + "; ".join(seed_problems)
            + ". A design seed must be disjoint from the other band and from the Stage B "
              "block 700000001-700000724, spares included: the runner treats any seed in "
              "DESIGN_SEEDS as smoke, so a mistyped one would be spent rather than "
              "exercised. Nothing is reported from an invalid block.")
    worlds = json.loads(PROTOCOL.read_text(encoding="utf-8"))[
        "sample_size"]["worlds_per_configuration"]
    cells = load_design_cells(cache)
    by_config = by_configuration(cells, worlds)
    failing = [label for label, row in by_config.items() if not row["pass"]]
    all_eligible = all(bool(c["eligible"]) for c in cells)
    return {
        "what_this_is":
            "The protocol's resolution rule preflighted on the 0.16.0 build, before "
            "the allocation record is signed. Four configurations x the consumed "
            "design seeds, in two bands of three, read from the runner's own cells. "
            "No engine ran here, no Stage B seed is allocated and no confirmatory "
            "world exists.",
        "status": {
            "verdict": ("PASS" if not failing
                        else "NOT DEMONSTRATED ON THE 0.16.0 DESIGN BLOCK"),
            "failing_configurations": failing,
            "bar_cycles": MIN_SD_CYCLES,
            "bar_source": "docs/di_transition_construct.json -> "
                          "stage_b_measurement_criteria.min_sd_cycles, restated in "
                          "docs/stage_b_protocol.json -> eligibility.resolution_rule",
            "threshold_moved": False,
            "uploads_nothing": "a failing preflight is not a result about onset and "
                               "does not re-score any verdict; it says the design "
                               "block does not demonstrate the criterion",
            "no_engine": "This module runs no engine and allocates no seed.",
        },
        "design_block": {
            "cells": len(cells),
            "configurations": list(CLAIMED),
            "design_seeds": list(DESIGN_SEEDS),
            "design_bands": {name: list(seeds) for name, seeds in BANDS},
            "seed_discipline": {
                "rule": "the bands are disjoint, and no design seed lies in "
                        "700000001-700000724 (spares included) or outside the positives",
                "checked_by": "benchmarks.stage_b_runner.design_seed_problems",
                "problems": seed_problems,
                "passed": not seed_problems,
            },
            "all_eligible": all_eligible,
            "cells_are": "consumed design-block seeds, smoke only, never Stage B seeds",
            "confirmatory_worlds_per_configuration": worlds,
        },
        "cells": cells,
        "by_configuration": by_config,
        "by_band_comparison": by_band_comparison(cells),
        "criterion_reachability": criterion_reachability(by_config, worlds),
        "prior_block_comparator": {
            "build": "0.9.0",
            "artifact": "docs/stage_b_runner.json",
            "per_config": prior_block_comparator(),
            "note": "the same rule applied to that block's realised onsets, where it "
                    "passed in every configuration. A comparator on another build; it "
                    "does not re-score that block's NOT SUPPORTED verdict.",
        },
        "design_record_comparator": design_record_comparator(),
        "stamp_provenance": dict(STAMP_PROVENANCE, evidence=list(STAMP_PROVENANCE["evidence"])),
        "limits": [
            "six design-block cells per configuration: the SD rests on five degrees of "
            "freedom, so this reports the spread these seeds show and does not estimate "
            "the confirmatory block's SD. The two bands are reported apart so a reader "
            "can see whether the reserve moved the spread; the pooled figure alone could "
            "not show that",
            "band 2 was reserved after band 1 had been read: it is a second look at the "
            "same question on fresh seeds, not a fresh question, and it moves no threshold",
            "the rule is evaluated on the confirmatory block's own realised onsets; "
            "the preflight cannot decide that evaluation, only whether the design "
            "block demonstrates the criterion beforehand",
            "the reachability figures assume a normal sample model and take the "
            "design-block SD as sigma; they are arithmetic on what was measured, not "
            "a prediction of the block",
            "no threshold was moved: the 3.0-cycle bar is read from the construct "
            "record, and changing it would be a protocol amendment with its own "
            "pre-registration",
        ],
    }


def check(path: Path = OUT) -> int:
    """The gate: the stored table must follow from the cells it stores, and from the
    runner's cells when they are present. It must also be able to fail, so it verifies
    its own comparison against a doctored copy."""
    stored = json.loads(path.read_text(encoding="utf-8"))
    body = {k: v for k, v in stored.items() if k not in STAMP_FIELDS}
    worlds = body["design_block"]["confirmatory_worlds_per_configuration"]
    problems: list[str] = []

    internal = by_configuration(body["cells"], worlds)
    for label in CLAIMED:
        if internal[label] != body["by_configuration"][label]:
            problems.append(f"{label}: stored table does not follow from the stored "
                            f"cells ({internal[label]} vs "
                            f"{body['by_configuration'][label]})")

    # The band split is checked against the stored cells too, not only against a fresh
    # build: a clone reads this artifact without the runner's cache, so a split that does
    # not follow from its own cells would otherwise go unchecked wherever it is quoted.
    internal_bands = by_band_comparison(body["cells"])
    if internal_bands != body["by_band_comparison"]:
        problems.append("the stored band split does not follow from the stored cells")

    fresh = None
    if all((Path(CACHE) / runner_cell_path(label, seed).name).exists()
           for label, seed in required_cells()):
        fresh = preflight()
        for key in ("status", "design_block", "cells", "by_configuration",
                    "by_band_comparison", "criterion_reachability",
                    "prior_block_comparator",
                    "design_record_comparator", "stamp_provenance", "limits"):
            if fresh[key] != body[key]:
                problems.append(f"{key}: stored artifact differs from a fresh build")

    # The provenance note must name this artifact's own bytes, and the check that says
    # so must be able to fire. A note that drifts from the stamp is a second stale
    # identity, which is the defect the note exists to close.
    problems.extend(provenance_problems(stored))
    doctored_note = json.loads(json.dumps(stored))
    doctored_note["stamp_provenance"]["bytes_digest"] = "0" * 64
    if not provenance_problems(doctored_note):
        problems.append("the provenance check cannot fail: a doctored digest was not "
                        "caught")

    # The gate must be able to fail: a single doctored SD has to be caught.
    tampered = json.loads(json.dumps(body))
    tampered["by_configuration"][CLAIMED[0]]["sd_cycles"] = \
        (tampered["by_configuration"][CLAIMED[0]]["sd_cycles"] or 0.0) + 1.0
    caught = by_configuration(tampered["cells"], worlds)[CLAIMED[0]] != \
        tampered["by_configuration"][CLAIMED[0]]
    if not caught:
        problems.append("the check cannot fail: a doctored SD was not caught")

    # The seed check must be able to fail: a Stage B integer in a band, and two bands
    # sharing a seed, are both refused.
    if not design_seed_problems((("band_1", DESIGN_BAND_1),
                                 ("band_2", DESIGN_BAND_1[:2] + (700000001,)))):
        problems.append("the seed check cannot fail: a Stage B seed in a band was "
                        "not caught")
    if not design_seed_problems((("band_1", DESIGN_BAND_1), ("band_2", DESIGN_BAND_1))):
        problems.append("the seed check cannot fail: two bands sharing seeds was "
                        "not caught")

    for problem in problems:
        print("FAIL: " + problem)
    if problems:
        return 1
    print("ok: the resolution-rule preflight follows from its cells"
          + ("" if fresh else " (runner cells absent; internal check only)"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify the stored artifact instead of writing it")
    args = parser.parse_args(argv)
    if args.check:
        return check()
    result = engine_stamp.stamp(preflight())
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "cells"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

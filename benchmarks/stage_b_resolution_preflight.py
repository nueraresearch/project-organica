"""Stage B's resolution-rule preflight, run before the 0.16.0 record is signed.

The protocol carries two measurement criteria for the predictor. The second one is
`eligibility.resolution_rule`: confirmed onset must vary *inside* a configuration, with
a within-configuration SD of at least `stage_b_measurement_criteria.min_sd_cycles`
(3.0 cycles), reported with the IQR, range and distinct-value count. It was calibrated
on the 0.9.x design records, where every claimed configuration passed.

This module asks that question of the **0.16.0 build** before any seed is allocated. It
reads the twelve design-block cells -- four configurations x the three consumed design
seeds -- that `stage_b_runner --cell` wrote on the shipped build, and it runs no engine
itself. The distribution function and the 3.0-cycle bar are imported from the construct
record rather than restated, so the preflight applies the protocol's rule and not a
conveniently different one.

It refuses to report on fewer than twelve cells: a preflight over ten would present a
subset as if it were the design block, which is the defect this module exists to avoid.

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
from benchmarks.stage_b_runner import CACHE, cell_path as runner_cell_path  # noqa: E402
from benchmarks.stage_b_stream_withholding import DESIGN_SEEDS  # noqa: E402

OUT = ROOT / "docs" / "stage_b_resolution_preflight.json"
PROTOCOL = ROOT / "docs" / "stage_b_protocol.json"
PRIOR_BLOCK = ROOT / "docs" / "stage_b_runner.json"
CONSTRUCT = ROOT / "docs" / "di_transition_construct.json"
STAMP_FIELDS = ("engine_version", "engine_commit", "engine_sha256", "runner")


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
            "the resolution-rule preflight is defined on all twelve design-block "
            f"cells; {len(missing)} are missing ({', '.join(missing)}). Run "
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
    worlds = json.loads(PROTOCOL.read_text(encoding="utf-8"))[
        "sample_size"]["worlds_per_configuration"]
    cells = load_design_cells(cache)
    by_config = by_configuration(cells, worlds)
    failing = [label for label, row in by_config.items() if not row["pass"]]
    all_eligible = all(bool(c["eligible"]) for c in cells)
    return {
        "what_this_is":
            "The protocol's resolution rule preflighted on the 0.16.0 build, before "
            "the allocation record is signed. Four configurations x three consumed "
            "design seeds, read from the runner's own cells. No engine ran here, no "
            "Stage B seed is allocated and no confirmatory world exists.",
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
            "all_eligible": all_eligible,
            "cells_are": "consumed design-block seeds, smoke only, never Stage B seeds",
            "confirmatory_worlds_per_configuration": worlds,
        },
        "cells": cells,
        "by_configuration": by_config,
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
        "limits": [
            "three design-block cells per configuration: the SD rests on two degrees "
            "of freedom, so this reports the spread it can see and does not estimate "
            "the confirmatory block's SD",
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

    fresh = None
    if all((Path(CACHE) / runner_cell_path(label, seed).name).exists()
           for label, seed in required_cells()):
        fresh = preflight()
        for key in ("status", "design_block", "cells", "by_configuration",
                    "criterion_reachability", "prior_block_comparator",
                    "design_record_comparator", "limits"):
            if fresh[key] != body[key]:
                problems.append(f"{key}: stored artifact differs from a fresh build")

    # The gate must be able to fail: a single doctored SD has to be caught.
    tampered = json.loads(json.dumps(body))
    tampered["by_configuration"][CLAIMED[0]]["sd_cycles"] = \
        (tampered["by_configuration"][CLAIMED[0]]["sd_cycles"] or 0.0) + 1.0
    caught = by_configuration(tampered["cells"], worlds)[CLAIMED[0]] != \
        tampered["by_configuration"][CLAIMED[0]]
    if not caught:
        problems.append("the check cannot fail: a doctored SD was not caught")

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

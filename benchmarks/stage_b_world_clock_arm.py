"""The Stage B world/clock arm: does the onset spread follow the arrival clock?

Why this exists
---------------
The 24 design-block cells on 0.16.0 put DI onset at 109-165 cycles with a
within-configuration SD of 0.47-1.57, against the protocol's 3.0-cycle bar, and
the second design band did not move it. The allocation record's section 7.2 says
what those cells cannot say: whether the compression is a **clock or world
parameter** rather than 0.16.0's DI dynamics. This module sets that arm up. It
allocates no Stage B seed and runs no cell unless `--run` is invoked.

What the baseline cells already show, and what they cannot
-----------------------------------------------------------
On every design-block cell the world places the late entities at
``round(horizon * ARRIVAL_FRACTION)`` = 0.25 x horizon, and onset lands 0-5 cycles
after that arrival in all four configurations (2:1 160 -> 161-165, 3:1 126 ->
126-128, 4:1 116 -> 116-119, 6:1 108 -> 109-111). Two consequences follow.

1. **Onset >= arrival is structural, not measured.** No late feature exists before
   the late entities arrive, so DI cannot be non-zero before arrival. The arm can
   falsify that onset *follows* arrival, not that it is bounded below by it.
2. **Baseline confounds configuration with horizon.** The four configurations have
   four horizons, so the cells show onset tracking a clock they never vary at a
   fixed horizon. A same-horizon perturbation is the missing measurement.

The baseline also has the property that decides what "re-centring" can mean: the
arrival cycle is a deterministic function of the horizon with **no across-seed
dispersion**, so under the clock hypothesis a longer horizon moves the mean onset
and leaves its SD where it is. The variable this arm perturbs is therefore the
clock's **across-seed dispersion**, not its level.

What varies, and what does not
------------------------------
One variable: the late entities' arrival cycle, moved by a fixed, balanced offset
per design seed (``+15, +9, +3, -3, -9, -15`` cycles, held constant across the four
configurations). Held: the build, the four support ratios, the six consumed design
seeds and their pairing, each configuration's horizon, the arrival fraction, events
per cycle, the noise rate, the withheld transition and its release rule, the onset
rule, and the 3.0-cycle bar. No outcome is scored and no Stage B seed is named.

Decision rule, frozen before the run
------------------------------------
Per configuration: ``d`` = arm onset - baseline onset, ``e`` = d - offset, and SD
over the six seeds.

* ``CLOCK_PARAMETER`` -- every configuration has ``max |e| <= 8`` **and**
  ``SD >= 3.0`` **and** ``SD >= 0.6 x SD(offsets)``. The spread follows the clock.
* ``LEVEL_TRACKS_SPREAD_COMPRESSED`` -- every configuration has ``max |e| <= 8``
  but the SD condition fails. The onset level tracks the clock; the spread does not
  follow it closely, and this arm cannot separate engine damping from partial following.
* ``INTRINSIC`` -- ``max |e| > 8`` somewhere **and** every configuration has
  ``|mean d| <= 3`` and ``SD < 3.0``. Onset does not follow the clock.
* ``INCONCLUSIVE`` -- none of the above.

The decision each outcome enables is in the plan artifact's ``decision_table``.
A positive and a negative result must lead to different decisions (AGENTS 30);
here they do: a clock result authorises designing a re-centred world with a
variable arrival, an intrinsic result closes re-centring for this build.

Modes
-----
    ./.venv/bin/python -m benchmarks.stage_b_world_clock_arm
        Write the frozen plan to docs/stage_b_world_clock_arm.json. No engine.

    ./.venv/bin/python -m benchmarks.stage_b_world_clock_arm --check
        Verify the stored plan against the world module, the preflight cells and
        the construct record, and prove the check can fail on a doctored plan.

    ./.venv/bin/python -m benchmarks.stage_b_world_clock_arm --run
        The 24 cells. Not invoked by the plan or by the suite; no cell runs here.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks import engine_stamp  # noqa: E402
from benchmarks.di_transition_construct import MIN_SD_CYCLES  # noqa: E402
from benchmarks.phase_l_campaign import ARRIVAL_FRACTION, EVENTS_PER_CYCLE, NOISE_RATE  # noqa: E402
from benchmarks.stage_b_onset_withholding import run_cell  # noqa: E402
from benchmarks.stage_b_protocol import CLAIMED  # noqa: E402
from benchmarks.stage_b_runner import design_seed_problems  # noqa: E402
from benchmarks.stage_b_stream_withholding import (  # noqa: E402
    CONFIG_RATIOS, CONFIRMATION_CYCLE, DESIGN_BANDS, DESIGN_SEEDS, LEARN_CYCLES,
    TEST_CYCLES, WITHHOLD, build_world,
)

OUT = ROOT / "docs" / "stage_b_world_clock_arm.json"
RUN_OUT = ROOT / "docs" / "stage_b_world_clock_arm_run.json"
PREFLIGHT = ROOT / "docs" / "stage_b_resolution_preflight.json"
PROTOCOL = ROOT / "docs" / "stage_b_protocol.json"

#: The one variable's levels, paired with DESIGN_SEEDS in declaration order.
#: Balanced (sum 0, SD 10.25) so the clock's mean arrival does not move and its
#: across-seed dispersion does: a level shift cannot separate the hypotheses.
OFFSETS = (15, 9, 3, -3, -9, -15)

#: Residual tolerance. The baseline lag is 0-5 cycles, so 8 leaves 3 cycles of
#: slack. It deliberately exceeds the 6-cycle spacing between adjacent offsets: the
#: verdict is aggregate (mean shift, SD and max |e|), not a per-seed attribution of
#: one onset to one offset, so a seed may sit near its neighbour's prediction without
#: changing which outcome the arm returns.
MAX_RESIDUAL_CYCLES = 8
#: A clock result needs the arm's SD to be most of the offsets' own SD, not merely
#: over the bar -- a weak pass would not show the spread follows the clock.
SD_SHARE_OF_OFFSETS = 0.6
#: An intrinsic result needs the mean shift to stay inside a few cycles while the
#: clock moved by up to 15.
MEAN_SHIFT_TOLERANCE_CYCLES = 3

STAMP_FIELDS = ("engine_version", "engine_commit", "engine_sha256", "runner")
FOLLOW_UP = LEARN_CYCLES + TEST_CYCLES + 1  # 101, protocol 4


def horizon(label: str) -> int:
    return CONFIRMATION_CYCLE[label] + FOLLOW_UP


def arrival(fraction: float, cycles: int, offset: int = 0) -> int:
    return max(1, int(round(cycles * fraction)) + offset)


def baseline_cells() -> dict[tuple[str, int], dict]:
    doc = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    return {(c["configuration"], c["seed"]): c for c in doc["cells"]}


def _build_block() -> str:
    doc = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    return "%s %s %s" % (doc["engine_version"], doc["engine_commit"], doc["engine_sha256"])


def plan() -> dict:
    problems = design_seed_problems(DESIGN_BANDS)
    if problems:
        raise SystemExit(
            "the design block is not a valid smoke block: " + "; ".join(problems)
            + ". The arm runs on the consumed design seeds only; a Stage B integer "
              "or a repeated band seed is refused before anything is derived.")
    cells = baseline_cells()
    missing = [(label, seed) for label in CLAIMED for seed in DESIGN_SEEDS
               if (label, seed) not in cells]
    if missing:
        raise SystemExit("the preflight artifact has no cell for " + ", ".join(
            f"{label}:{seed}" for label, seed in missing))

    rows = []
    for label in CLAIMED:
        cycles = horizon(label)
        base_arrival = arrival(ARRIVAL_FRACTION, cycles)
        for seed, offset in zip(DESIGN_SEEDS, OFFSETS):
            cell = cells[(label, seed)]
            onset = cell["onset"]
            if onset is None:
                raise SystemExit(f"{label}:{seed} has no baseline onset; the arm needs one")
            if cell.get("horizon") != cycles:
                raise SystemExit(
                    f"{label}:{seed} was measured on a {cell.get('horizon')}-cycle world, "
                    f"but the arm's horizon is {cycles}; the arrival arithmetic and the "
                    "eligibility rule would describe a different world")
            if cell.get("censored") or not cell.get("eligible", False):
                raise SystemExit(
                    f"{label}:{seed} is censored or ineligible; the arm needs an "
                    "uncensored, eligible baseline cell to compare against")
            rows.append({
                "configuration": label,
                "seed": seed,
                "horizon_cycles": cycles,
                "arrival_fraction": ARRIVAL_FRACTION,
                "arrival_offset_cycles": offset,
                "baseline_arrival_cycle": base_arrival,
                "arrival_cycle": arrival(ARRIVAL_FRACTION, cycles, offset),
                "baseline_onset": onset,
                "baseline_lag_cycles": onset - base_arrival,
                "predicted_onset_under_clock": onset + offset,
                "eligible_under_clock_prediction":
                    onset + offset + FOLLOW_UP <= cycles,
            })

    offset_sd = statistics.pstdev(OFFSETS)
    return {
        "not_a_result": True,
        "what_this_is":
            "The frozen plan for the Stage B world/clock arm. It moves the late "
            "entities' arrival cycle by one fixed offset per design seed and holds "
            "everything else constant, to decide whether the compressed DI-onset "
            "spread is the world's arrival clock or the build's DI dynamics. No "
            "Stage B seed is allocated and no cell has run.",
        "status": {
            "state": "FROZEN, NOT RUN",
            "cells_run": 0,
            "stage_b_seeds_allocated": 0,
            "stage_b_seeds_named": 0,
            "seeds_used": "the six consumed design seeds, smoke only",
            "engine_ran_by_this_module": False,
            "gate_passed": True,
            "gate_passed_on": "2026-12-03",
            "owner_decision_needed_to_run": False,
            "why_not_need_owner_decision":
                "design seeds are consumed smoke seeds and the runner's allocation "
                "guard only covers the 724-integer Stage B block. Running the arm is "
                "the agent's build work; spending a Stage B seed is not, and this arm "
                "names none.",
        },
        "build": {
            "engine": _build_block(),
            "note": "read from docs/stage_b_protocol.json, the same identity the "
                    "allocation record pins. Re-pinned to 0.16.1 on 2026-12-10 "
                    "(from 0.16.0, whose stamp records engine_commit 716da31: "
                    "the pin's checkout, not the commit that holds those bytes; "
                    "they are the 0.16.0 file map first committed at 3e2412f) "
                    "with the allocation record's header: organica/ is "
                    "byte-identical to the 0.16.0 build 3e2412f except the "
                    "__version__ line, so the cells, offsets and decision rule "
                    "are unchanged and the re-pin allocates no seed and runs no "
                    "cell. A different build voids the plan",
        },
        "question": {
            "two_hypotheses": {
                "clock": "the onset spread is the arrival clock's: onset follows the "
                         "late entities' arrival, and the compression is that clock's "
                         "determinism (a fixed 0.25 x horizon with no seed dispersion)",
                "intrinsic": "the onset spread is the build's DI dynamics: onset does not "
                             "follow the arrival clock, so no world/clock change can "
                             "restore the 3.0-cycle SD",
            },
            "what_the_baseline_already_shows":
                "onset lands 0-5 cycles after arrival on all 24 design cells, but the "
                "four configurations confound clock with horizon and the arrival is "
                "deterministic. The arm perturbs arrival at a fixed horizon per "
                "configuration and gives the clock across-seed dispersion.",
            "structural_lower_bound":
                "onset >= arrival is not a measurement: no late feature exists before "
                "the late entities arrive, so DI cannot be non-zero earlier. The arm "
                "tests whether onset FOLLOWS arrival, not whether it can precede it.",
        },
        "variable": {
            "name": "arrival_offset_cycles",
            "levels": list(OFFSETS),
            "paired_with": list(DESIGN_SEEDS),
            "mean": statistics.fmean(OFFSETS),
            "sd": round(offset_sd, 4),
            "balanced": sum(OFFSETS) == 0 and len(set(OFFSETS)) == len(OFFSETS),
            "why_dispersion_and_not_level":
                "the baseline arrival is a deterministic function of the horizon with "
                "zero across-seed SD, so moving the level cannot move the SD. Under "
                "the clock hypothesis a longer horizon moves the mean and leaves the "
                "spread compressed; the clock's dispersion is what can put SD over "
                "the 3.0 bar.",
        },
        "held_constant": {
            "configurations": list(CLAIMED),
            "support_ratios": {label: list(CONFIG_RATIOS[label]) for label in CLAIMED},
            "horizon_rule": "confirmation cycle + 101, per configuration",
            "horizons_cycles": {label: horizon(label) for label in CLAIMED},
            "arrival_fraction": ARRIVAL_FRACTION,
            "events_per_cycle": EVENTS_PER_CYCLE,
            "noise_rate": NOISE_RATE,
            "withheld_transition": {"from": WITHHOLD[0], "to": WITHHOLD[1]},
            "withhold_release": "confirmation cycle + 50 learning cycles",
            "onset_rule": "first cycle of the first 10-cycle sustained non-zero run",
            "bar_cycles": MIN_SD_CYCLES,
            "bar_source": "docs/di_transition_construct.json -> "
                          "stage_b_measurement_criteria.min_sd_cycles",
            "outcome_scored": False,
        },
        "cells": {
            "count": len(rows),
            "per_configuration": len(DESIGN_SEEDS),
            "rows": rows,
        },
        "decision_rules": {
            "per_configuration": {
                "d": "arm onset - baseline onset for the same configuration and seed",
                "e": "d - arrival_offset_cycles",
                "sd": "population SD of the six arm onsets",
            },
            "clock_parameter": {
                "every_configuration": [
                    "max |e| <= %d" % MAX_RESIDUAL_CYCLES,
                    "sd >= %.1f" % MIN_SD_CYCLES,
                    "sd >= %.1f x %.4f" % (SD_SHARE_OF_OFFSETS, offset_sd),
                ],
            },
            "level_tracks_spread_compressed": {
                "every_configuration": ["max |e| <= %d" % MAX_RESIDUAL_CYCLES],
                "and_not": "clock_parameter",
            },
            "intrinsic": {
                "some_configuration": "max |e| > %d" % MAX_RESIDUAL_CYCLES,
                "every_configuration": [
                    "|mean d| <= %d" % MEAN_SHIFT_TOLERANCE_CYCLES,
                    "sd < %.1f" % MIN_SD_CYCLES,
                ],
            },
            "inconclusive": "none of the above; the arm separated nothing",
        },
        "predictions_frozen_before_the_run": {
            "clock_parameter": "CLOCK_PARAMETER: onset = baseline onset + offset within "
                               "%d cycles in every configuration, and the arm SD is "
                               "%.1f-%.1f cycles because the offsets' SD is %.2f"
                               % (MAX_RESIDUAL_CYCLES, SD_SHARE_OF_OFFSETS * offset_sd,
                                  offset_sd + 5.0, offset_sd),
            "intrinsic": "INTRINSIC: onset stays at its baseline value, so the mean "
                         "shift is ~0 and the SD stays below %.1f despite arrival "
                         "moving by up to 15 cycles" % MIN_SD_CYCLES,
            "what_would_surprise_the_arm":
                "LEVEL_TRACKS_SPREAD_COMPRESSED: the onset level tracks the clock but "
                "the spread does not follow it closely, which engine damping and "
                "partial following both produce. It is a real third outcome, not a "
                "failed clock result, and it does not by itself show that no re-centred "
                "design could clear the 3.0-cycle bar.",
            "not_a_prediction":
                "the arm scores no behavioural outcome and says nothing about the "
                "onset-outcome relation or the Stage B claim",
        },
        "decision_table": {
            "CLOCK_PARAMETER":
                "the spread follows the world's arrival clock. Re-centring the "
                "horizon alone cannot satisfy the 3.0 bar (a deterministic clock has "
                "no dispersion); any re-centred study must vary the arrival cycle "
                "across seeds, and that is a new pre-registration with its own "
                "allocation under DECISION-STAGE-B-SEQUENCE section D14, the owner's "
                "decision, not this arm's.",
            "LEVEL_TRACKS_SPREAD_COMPRESSED":
                "the onset level tracks the clock, but the spread does not follow it "
                "closely enough to call the compression a clock property: engine "
                "damping and partial following are the same arithmetic, and this arm "
                "cannot separate them. No re-centring that keeps this arm's residual "
                "tolerance and 0.6 share floor passes its clock test; a re-centred "
                "study whose only change is a larger dispersion could clear the "
                "3.0-cycle bar without the spread following the clock, which is why it "
                "would need its own residual test. The remaining routes are a different "
                "predictor or an amended criterion with a new measurement basis, "
                "neither of which this arm authorises.",
            "INTRINSIC":
                "onset does not follow the arrival clock; the compression is the "
                "build's DI dynamics. Re-centring the clock is closed for this build, and the "
                "only remaining route to Option A is an amended criterion re-derived "
                "on data it does not judge (AGENTS 19).",
            "INCONCLUSIVE":
                "the arm separated nothing. Do not spend the Stage B block, and do not "
                "read a null as either hypothesis.",
        },
        "eligibility": {
            "rule": "onset + 101 <= horizon",
            "all_predictions_eligible": all(r["eligible_under_clock_prediction"]
                                            for r in rows),
            "max_predicted_onset": max(r["predicted_onset_under_clock"] for r in rows),
            "min_horizon": min(r["horizon_cycles"] for r in rows),
        },
        "seed_discipline": {
            "rule": "the six design seeds, disjoint bands, none in 700000001-700000724",
            "checked_by": "benchmarks.stage_b_runner.design_seed_problems",
            "problems": problems,
            "passed": not problems,
            "stage_b_seed_named": False,
        },
        "stop_condition":
            "One block of 24 cells, one verdict from the frozen rule, and one dated "
            "entry in the manual. The arm may be fixed if found wrong; no level, "
            "configuration, seed, gate or decision rule may be added afterwards.",
        "limits": [
            "the baseline is a deterministic arrival at a fixed fraction of the "
            "horizon, so this arm tests the clock's dispersion, not every clock "
            "parameter (events per cycle, noise and the arrival fraction are held)",
            "onset >= arrival is structural, so a clock result is about following, "
            "not about precedence",
            "six design seeds per configuration: the SD rests on five degrees of "
            "freedom, and this is a smoke arm, not a Stage B block",
            "the offsets are a fixed balanced schedule rather than a random draw, so "
            "the arm measures a known clock SD instead of estimating one",
            "no behavioural outcome is scored: a clock result says nothing about the "
            "onset-outcome relation",
            "the four configurations differ in horizon as well as support ratio, and "
            "the arm keeps each at its own horizon; it does not isolate ratio from "
            "horizon",
        ],
    }


def check(path: Path = OUT) -> int:
    stored = json.loads(path.read_text(encoding="utf-8"))
    body = {k: v for k, v in stored.items() if k not in STAMP_FIELDS}
    fresh = plan()
    problems: list[str] = []
    live = "%s %s %s" % (engine_stamp.engine_version(), engine_stamp.pinned_commit(),
                         engine_stamp.engine_sha256())
    if fresh["build"]["engine"] != live:
        problems.append(
            "the plan's build does not match the engine running this check: plan "
            f"{fresh['build']['engine']!r}, live {live!r}; a different build voids the plan")
    for key in fresh:
        if fresh[key] != body.get(key):
            problems.append(f"{key}: stored plan differs from a fresh derivation")
    unexpected = sorted(set(body) - set(fresh))
    if unexpected:
        problems.append("stored plan carries keys a fresh derivation does not: "
                        + ", ".join(unexpected))

    # The gate must be able to fail: a one-cycle change to a prediction is caught
    # by the same comparison the gate runs above.
    tampered = json.loads(json.dumps(body))
    tampered["cells"]["rows"][0]["predicted_onset_under_clock"] += 1
    caught = any(fresh[key] != tampered.get(key) for key in fresh)
    if not caught:
        problems.append("the check cannot fail: a doctored prediction was not caught")

    # The seed check must be able to fail: a Stage B integer and a repeated band
    # seed are both refused.
    if not design_seed_problems((("band_1", DESIGN_SEEDS),
                                 ("band_2", DESIGN_SEEDS[:1] + (700000001,)))):
        problems.append("the seed check cannot fail: a Stage B seed was not caught")

    # One variable, and the clock's mean must not move.
    offsets = [r["arrival_offset_cycles"] for r in body["cells"]["rows"]]
    if len(set(offsets)) != len(OFFSETS) or sum(offsets) != 0:
        problems.append("the offsets are not the declared balanced set")
    if any(r["arrival_offset_cycles"] == 0 for r in body["cells"]["rows"]):
        problems.append("a zero offset would repeat the baseline instead of perturbing it")
    if any(r["baseline_arrival_cycle"] + r["arrival_offset_cycles"] != r["arrival_cycle"]
           for r in body["cells"]["rows"]):
        problems.append("an arrival cycle does not equal the baseline plus its offset")

    for problem in problems:
        print("FAIL: " + problem)
    if problems:
        return 1
    state = "run" if RUN_OUT.exists() else "not run"
    print(f"ok: the arrival-clock arm plan follows from its cells (state: {state})")
    return 0


def verdict(rows: list[dict], baseline: dict[tuple[str, int], dict]) -> dict:
    offset_sd = statistics.pstdev(OFFSETS)
    per_config = {}
    for label in CLAIMED:
        arm = [r for r in rows if r["configuration"] == label]
        onsets = [r["onset"] for r in arm]
        d = [r["onset"] - baseline[(label, r["seed"])]["onset"] for r in arm]
        e = [x - r["arrival_offset_cycles"] for x, r in zip(d, arm)]
        sd = statistics.pstdev(onsets) if len(onsets) > 1 else 0.0
        per_config[label] = {
            "cells": len(arm),
            "onsets": onsets,
            "sd_cycles": round(sd, 4),
            "sd_over_bar": bool(sd >= MIN_SD_CYCLES),
            "sd_share_of_offsets": round(sd / offset_sd, 4) if offset_sd else None,
            "max_abs_residual_cycles": max(abs(x) for x in e),
            "mean_shift_cycles": round(statistics.fmean(d), 4),
            "residuals_within_tolerance": max(abs(x) for x in e) <= MAX_RESIDUAL_CYCLES,
        }
    residual_ok = all(r["residuals_within_tolerance"] for r in per_config.values())
    sd_ok = all(r["sd_over_bar"] and r["sd_share_of_offsets"] >= SD_SHARE_OF_OFFSETS
                for r in per_config.values())
    mean_ok = all(abs(r["mean_shift_cycles"]) <= MEAN_SHIFT_TOLERANCE_CYCLES
                  for r in per_config.values())
    spread_compressed = all(not r["sd_over_bar"] for r in per_config.values())
    if residual_ok and sd_ok:
        name = "CLOCK_PARAMETER"
    elif residual_ok:
        name = "LEVEL_TRACKS_SPREAD_COMPRESSED"
    elif mean_ok and spread_compressed:
        name = "INTRINSIC"
    else:
        name = "INCONCLUSIVE"
    return {"verdict": name, "per_configuration": per_config}


def run() -> int:
    if check() != 0:
        raise SystemExit("the arm's plan does not pass its own gate; no cell runs")
    baseline = baseline_cells()
    rows = []
    for label in CLAIMED:
        for seed, offset in zip(DESIGN_SEEDS, OFFSETS):
            expected_arrival = arrival(ARRIVAL_FRACTION, horizon(label), offset)
            cell = run_cell(label, seed, cycles=horizon(label), checkpoint=False,
                            arrival_offset=offset)
            if cell.get("onset") is None:
                raise SystemExit(
                    f"{label}:{seed} offset {offset:+d} has no qualifying onset; the "
                    "arm cannot be read from a censored cell and one is not zero")
            if cell["arrival_cycle"] != expected_arrival:
                raise SystemExit(
                    f"{label}:{seed} offset {offset:+d} did not move the clock: arrival "
                    f"{cell['arrival_cycle']} (recorded offset {cell['arrival_offset']}), "
                    f"expected {expected_arrival}. The arm's one variable did not vary, "
                    "and a null from an unperturbed run is not an INTRINSIC result "
                    "(AGENTS rule 13a).")
            rows.append({
                "configuration": label,
                "seed": seed,
                "arrival_offset_cycles": offset,
                "arrival_cycle": cell["arrival_cycle"],
                "onset": cell["onset"],
            })
    result = {
        "what_this_is": "The arrival-clock arm's 24 cells, scored by the rule frozen "
                        "in docs/stage_b_world_clock_arm.json.",
        "plan": OUT.name,
        "cells": rows,
        **verdict(rows, baseline),
        "limits": json.loads(OUT.read_text(encoding="utf-8"))["limits"],
    }
    RUN_OUT.write_text(json.dumps(engine_stamp.stamp(result), indent=2) + "\n",
                       encoding="utf-8")
    print("verdict:", result["verdict"])
    for label, row in result["per_configuration"].items():
        print(f"  {label}: SD {row['sd_cycles']} | {row['onsets']} | "
              f"max|e| {row['max_abs_residual_cycles']} | mean d {row['mean_shift_cycles']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify the stored plan instead of writing it")
    parser.add_argument("--run", action="store_true",
                        help="run the 24 design cells and score the frozen rule")
    args = parser.parse_args(argv)
    if args.check:
        return check()
    if args.run:
        return run()
    result = engine_stamp.stamp(plan())
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "cells": result["cells"]["count"],
        "offsets": result["variable"]["levels"],
        "offset_sd": result["variable"]["sd"],
        "all_predictions_eligible": result["eligibility"]["all_predictions_eligible"],
        "state": result["status"]["state"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

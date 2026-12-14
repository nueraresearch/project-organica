"""S2 -- does removing question generation move the BELIEF count?

The P3 reversal (`docs/verdicts.json`, P3) says removing question generation
*raised* the development measure.  M5 is a sum of four categories
(beliefs + questions + dreams + experiments), and the arm that deletes the
question layer deletes a category the sum counts.  So the reversal can be
bookkeeping, and the frozen P3 test could not tell.

This harness asks one question: when the question layer is removed, does the
number of distinct beliefs ever formed move?  If it does not, the reversal is
bookkeeping.  Protocol: `docs/P3-QUESTION-GENERATION-PREREGISTRATION.md`,
Addendum A, section A.4.

    python -m benchmarks.p3_belief_replication --measure --workers 2
    python -m benchmarks.p3_belief_replication --finish
    python -m benchmarks.p3_belief_replication --render
    python -m benchmarks.p3_belief_replication --check

The ablation is an in-process subclass (rule 31).  The observer is the sleep
report the engine already returns, so no hook is added and no engine file is
touched (rule 17c: prefer assembly over instrumentation).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from organica.branch_streams import (                    # noqa: E402
    NEUTRAL_HUB, NEUTRAL_PETALS, lattice_designs, lattice_stream)
from organica.memory import MemoryService                # noqa: E402
from organica.paths import temp_db                       # noqa: E402
from organica.streams import EVENTS_PER_CYCLE             # noqa: E402
from benchmarks import engine_stamp                      # noqa: E402
from benchmarks.force_matrix import COLONIES             # noqa: E402

PARTS = ROOT / "docs" / "p3_belief_replication" / "parts"
ARTIFACT = ROOT / "docs" / "p3_belief_replication.json"
DOC = ROOT / "docs" / "P3-BELIEF-REPLICATION.md"
PREREG = ROOT / "docs" / "P3-QUESTION-GENERATION-PREREGISTRATION.md"

ARMS = ("FULL", "NO_QUESTIONS")
ROTATIONS = tuple(range(8))
REPLICATE_ROTATION = 0
CYCLES = 3000
STIMULUS_DESIGN = "L1_hub1_t3_disjoint"
WORLD = "lattice_L1"
ENGINE_SEED = 20261023
BOOTSTRAP_REPLICATES = 10000
BOOTSTRAP_SEED = 20261214
DECISION_LEVEL = 0.95
ITEM_FLOOR = 1
CATEGORIES = ("beliefs", "questions", "theories", "dreams",
              "investigations", "experiments")
M5_CATEGORIES = ("beliefs", "questions", "dreams", "experiments")
LABELS = ("BOOKKEEPING", "BELIEFS_RISE", "BELIEFS_FALL", "INCONCLUSIVE", "VOID")


# ==================================================================
# The stimulus
# ==================================================================

def base_stream() -> list[str]:
    designs = lattice_designs(NEUTRAL_HUB, NEUTRAL_PETALS)
    return lattice_stream(designs[STIMULUS_DESIGN]["triangles"])


def rotated(events: list[str], rotation: int) -> list[str]:
    """A phase offset of the same experience.

    The stream is unrotated at rotation 0, so rotation 0 is the campaign's own
    stimulus and a reader can compare it with `docs/force_matrix.json`.
    """
    if not 0 <= rotation < len(events):
        raise ValueError("rotation out of range")
    return events[rotation:] + events[:rotation]


# ==================================================================
# One cell
# ==================================================================

def run_cell(arm: str, rotation: int, cycles: int = CYCLES,
             replicate: bool = False) -> dict:
    """Run one arm on one rotation and record what it discovered, and when."""
    events = rotated(base_stream(), rotation)
    cls, _description = COLONIES[arm]
    db = temp_db("p3bel_%s_%d%s.db" % (arm, rotation, "_rep" if replicate else ""))
    db.unlink(missing_ok=True)
    memory = MemoryService(db_path=str(db))
    service = cls(memory)
    if hasattr(service, "_rng"):
        service._rng.seed(ENGINE_SEED)

    first_seen: dict[str, dict[str, int]] = {name: {} for name in CATEGORIES}
    live_beliefs: list[int] = []
    live_theories: list[int] = []
    question_cycles = 0
    t0 = time.time()
    try:
        for text in events:
            memory.store(text, event_type="event", source="seed:bootstrap")
        for cycle in range(cycles):
            start = (cycle * EVENTS_PER_CYCLE) % len(events)
            for text in events[start:start + EVENTS_PER_CYCLE]:
                memory.store(text, event_type="event", source="cycle:%d" % cycle)
            report = service.run_sleep_cycle()
            produced = {
                "beliefs": report.hypotheses,
                "questions": report.questions,
                "theories": report.theories,
                "dreams": report.dreams,
                "investigations": report.investigations,
                "experiments": report.experiments,
            }
            for name, items in produced.items():
                for item in items:
                    first_seen[name].setdefault(item.id, cycle + 1)
            live_beliefs.append(len(report.hypotheses))
            live_theories.append(len(report.theories))
            if report.questions:
                question_cycles += 1
        elapsed = round(time.time() - t0, 1)
    finally:
        memory.close()
        db.unlink(missing_ok=True)

    counts = {name: len(first_seen[name]) for name in CATEGORIES}
    first_reach = {name: (max(first_seen[name].values()) if first_seen[name] else None)
                   for name in CATEGORIES}
    m5_total = sum(counts[name] for name in M5_CATEGORIES)
    return {
        "arm": arm,
        "rotation": rotation,
        "replicate": replicate,
        "cycles": cycles,
        "engine_seed": ENGINE_SEED,
        "stimulus": WORLD,
        "stimulus_design": STIMULUS_DESIGN,
        "counts": counts,
        "first_reach_cycle": first_reach,
        "m5_total": m5_total,
        "m5_rate_per_100_cycles": round(100 * m5_total / cycles, 3),
        "question_cycles": question_cycles,
        "live_beliefs_tail_min": min(live_beliefs[-max(1, cycles // 10):]),
        "live_theories_tail_min": min(live_theories[-max(1, cycles // 10):]),
        "seconds": elapsed,
    }


def cell_name(arm: str, rotation: int, replicate: bool) -> str:
    return "%s_r%d%s" % (arm, rotation, "_rep" if replicate else "")


def part_path(arm: str, rotation: int, replicate: bool) -> Path:
    return PARTS / ("%s.json" % cell_name(arm, rotation, replicate))


def write_part(cell: dict) -> Path:
    path = part_path(cell["arm"], cell["rotation"], cell["replicate"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(engine_stamp.stamp(cell), indent=1) + "\n",
                    encoding="utf-8")
    return path


def load_parts() -> list[dict]:
    cells = []
    for arm in ARMS:
        for rotation in ROTATIONS:
            for replicate in (False, True) if rotation == REPLICATE_ROTATION else (False,):
                path = part_path(arm, rotation, replicate)
                if not path.exists():
                    raise SystemExit("missing part %s" % path.name)
                cell = json.loads(path.read_text(encoding="utf-8"))
                if (cell.get("arm"), cell.get("rotation"), cell.get("replicate")) != (
                        arm, rotation, replicate):
                    raise SystemExit("part %s does not hold its own cell" % path.name)
                if cell.get("cycles") != CYCLES:
                    raise SystemExit("part %s is not a %d-cycle cell" % (path.name, CYCLES))
                cells.append(cell)
    return cells


# ==================================================================
# The statistics
# ==================================================================

def paired_differences(cells: list[dict], measure: str) -> list[dict]:
    by_cell = {(c["arm"], c["rotation"], c["replicate"]): c for c in cells}
    out = []
    for rotation in ROTATIONS:
        full = by_cell[("FULL", rotation, False)]
        ablation = by_cell[("NO_QUESTIONS", rotation, False)]
        out.append({
            "rotation": rotation,
            "full": full["counts"][measure],
            "no_questions": ablation["counts"][measure],
            "delta": ablation["counts"][measure] - full["counts"][measure],
        })
    return out


def bootstrap_interval(values: list[int], level: float = DECISION_LEVEL,
                       replicates: int = BOOTSTRAP_REPLICATES,
                       seed: int = BOOTSTRAP_SEED) -> dict:
    """Percentile interval of the mean, resampling the rotations."""
    if not values:
        return {"mean": None, "low": None, "high": None, "n": 0}
    rng = random.Random(seed)
    n = len(values)
    means = [statistics.fmean([values[rng.randrange(n)] for _ in range(n)])
             for _ in range(replicates)]
    means.sort()
    alpha = (1.0 - level) / 2.0
    low = means[int(math.floor(alpha * (replicates - 1)))]
    high = means[int(math.ceil((1.0 - alpha) * (replicates - 1)))]
    return {"mean": round(statistics.fmean(values), 4), "low": round(low, 4),
            "high": round(high, 4), "n": n}


def floor_from_replicates(cells: list[dict]) -> dict:
    by_cell = {(c["arm"], c["rotation"], c["replicate"]): c for c in cells}
    per_arm = {}
    for arm in ARMS:
        first = by_cell[(arm, REPLICATE_ROTATION, False)]["counts"]["beliefs"]
        second = by_cell[(arm, REPLICATE_ROTATION, True)]["counts"]["beliefs"]
        per_arm[arm] = {"first": first, "second": second, "difference": abs(first - second)}
    largest = max(ITEM_FLOOR, max(row["difference"] for row in per_arm.values()))
    return {"per_arm": per_arm, "largest_difference": largest, "floor": largest,
            "rule": "larger of one item and the maximum absolute replicate difference"}


def gates_for(cells: list[dict], floor: dict | None = None) -> dict:
    floor = floor or floor_from_replicates(cells)
    index = {(c["arm"], c["rotation"], c["replicate"]): c for c in cells}
    filled = all((arm, rotation, False) in index for arm in ARMS for rotation in ROTATIONS)
    full_rotations = [index[("FULL", rotation, False)] for rotation in ROTATIONS]
    ablation_rotations = [index[("NO_QUESTIONS", rotation, False)] for rotation in ROTATIONS]
    intervention = all(
        cell["counts"]["questions"] == 0 and cell["question_cycles"] == 0
        for cell in ablation_rotations
    ) and all(
        cell["counts"]["questions"] > 0 and cell["question_cycles"] > 0
        for cell in full_rotations
    )
    endpoint = all(
        cell["m5_total"] == sum(cell["counts"][name] for name in M5_CATEGORIES)
        for cell in cells
    )
    return {
        "G1_intervention": bool(intervention),
        "G2_rotation_live": len({cell["counts"]["beliefs"] for cell in full_rotations}) > 1,
        "G3_paired_completeness": (bool(filled)
                                   and len(cells) == len(ARMS) * len(ROTATIONS) + len(ARMS)),
        "G4_reference_alive": all(
            cell["live_beliefs_tail_min"] > 0 and cell["live_theories_tail_min"] > 0
            for cell in full_rotations
        ),
        "G5_floor_measurable": all(
            (arm, REPLICATE_ROTATION, True) in index for arm in ARMS
        ),
        "G6_endpoint_is_the_claim": bool(endpoint),
    }


def label_for(cells: list[dict], gates: dict, interval: dict, floor: dict) -> str:
    if not all(gates.values()):
        return "VOID"
    f = floor["floor"]
    low, high = interval["low"], interval["high"]
    if low is None or high is None:
        return "INCONCLUSIVE"
    if low > f:
        return "BELIEFS_RISE"
    if high < -f:
        return "BELIEFS_FALL"
    if low >= -f and high <= f:
        return "BOOKKEEPING"
    return "INCONCLUSIVE"


# ==================================================================
# The artifact
# ==================================================================

def build() -> dict:
    cells = load_parts()
    floor = floor_from_replicates(cells)
    gates = gates_for(cells, floor)
    pairs = paired_differences(cells, "beliefs")
    interval = bootstrap_interval([row["delta"] for row in pairs])
    label = label_for(cells, gates, interval, floor)
    decomposition = []
    for name in CATEGORIES:
        rows = paired_differences(cells, name)
        decomposition.append({
            "category": name,
            "full_mean": round(statistics.fmean([row["full"] for row in rows]), 3),
            "no_questions_mean": round(statistics.fmean([row["no_questions"] for row in rows]), 3),
            "delta_mean": round(statistics.fmean([row["delta"] for row in rows]), 3),
            "counted_by_m5": name in M5_CATEGORIES,
        })
    return {
        "question": "Does removing question generation move the belief count?",
        "protocol": PREREG.relative_to(ROOT).as_posix(),
        "protocol_section": "Addendum A, section A.4 (frozen 2026-12-14)",
        "world": WORLD,
        "stimulus_design": STIMULUS_DESIGN,
        "arms": list(ARMS),
        "rotations": list(ROTATIONS),
        "cycles": CYCLES,
        "engine_seed": ENGINE_SEED,
        "primary_measure": "distinct beliefs ever formed by cycle %d" % CYCLES,
        "decision_level": DECISION_LEVEL,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "floor": floor,
        "gates": gates,
        "pairs": pairs,
        "primary": interval,
        "sign": {
            "higher": sum(1 for row in pairs if row["delta"] > 0),
            "lower": sum(1 for row in pairs if row["delta"] < 0),
            "equal": sum(1 for row in pairs if row["delta"] == 0),
        },
        "decomposition": decomposition,
        "label": label,
        "cells": cells,
    }


def validate(artifact: dict) -> list[str]:
    found: list[str] = []
    try:
        cells = load_parts()
    except SystemExit as error:
        return [str(error)]
    floor = floor_from_replicates(cells)
    if artifact.get("floor") != floor:
        found.append("the artifact's floor does not match the committed parts")
    gates = gates_for(cells, floor)
    if artifact.get("gates") != gates:
        found.append("the artifact's gates do not match the committed parts")
    pairs = paired_differences(cells, "beliefs")
    if artifact.get("pairs") != pairs:
        found.append("the artifact's paired differences do not match the parts")
    interval = bootstrap_interval([row["delta"] for row in pairs])
    if artifact.get("primary") != interval:
        found.append("the artifact's interval does not match its own pairs")
    if artifact.get("label") != label_for(cells, gates, interval, floor):
        found.append("the artifact's label is not the one its cells imply")
    if artifact.get("label") not in LABELS:
        found.append("label %r is not one of the frozen labels" % artifact.get("label"))
    if artifact.get("rotations") != list(ROTATIONS):
        found.append("the artifact's rotations are not the frozen block")
    if artifact.get("cycles") != CYCLES:
        found.append("the artifact's horizon is not %d" % CYCLES)
    if artifact.get("cells") != cells:
        found.append("the artifact's per-cell facts do not equal the parts")
    total = sum(row["delta_mean"] for row in artifact.get("decomposition") or []
                if row["counted_by_m5"])
    if artifact.get("decomposition"):
        gate_total = sum(c["m5_total"] for c in cells if c["arm"] == "NO_QUESTIONS"
                         and not c["replicate"])
        gate_full = sum(c["m5_total"] for c in cells if c["arm"] == "FULL"
                        and not c["replicate"])
        expected = round((gate_total - gate_full) / len(ROTATIONS), 3)
        if abs(total - expected) > 0.01:
            found.append("the decomposition does not sum to the paired M5 difference")
    return found


def finish() -> dict:
    artifact = build()
    problems = validate(artifact)
    if problems:
        raise SystemExit("refusing to write: " + "; ".join(problems))
    ARTIFACT.write_text(json.dumps(engine_stamp.stamp(artifact), indent=1) + "\n",
                        encoding="utf-8")
    return artifact


def render(artifact: dict) -> str:
    primary = artifact["primary"]
    floor = artifact["floor"]["floor"]
    lines = [
        "# Does removing question generation move the belief count? — result",
        "",
        "Generated from `docs/p3_belief_replication.json` by "
        "`python -m benchmarks.p3_belief_replication --render`. Do not edit by hand.",
        "",
        "Protocol: `docs/P3-QUESTION-GENERATION-PREREGISTRATION.md`, Addendum A, "
        "section A.4 (frozen 2026-12-14). World: `%s`, design `%s`, %d cycles, "
        "%d rotations, engine seed `%d`."
        % (artifact["world"], artifact["stimulus_design"], artifact["cycles"],
           len(artifact["rotations"]), artifact["engine_seed"]),
        "",
        "**Label: `%s`**" % artifact["label"],
        "",
        "**Primary** — %s. Paired `NO_QUESTIONS` − `FULL`, %d rotations, "
        "%.0f%% percentile bootstrap, %d replicates: mean **%s**, interval "
        "**[%s, %s]**; floor **%s** item(s). Higher on %d rotations, lower on %d, "
        "equal on %d."
        % (artifact["primary_measure"], primary["n"], 100 * artifact["decision_level"],
           artifact["bootstrap_replicates"], primary["mean"], primary["low"],
           primary["high"], floor, artifact["sign"]["higher"],
           artifact["sign"]["lower"], artifact["sign"]["equal"]),
        "",
        "## Per rotation",
        "",
        "| Rotation | `FULL` beliefs | `NO_QUESTIONS` beliefs | Difference |",
        "| --- | --- | --- | --- |",
    ]
    for row in artifact["pairs"]:
        lines.append("| %d | %d | %d | %+d |" % (row["rotation"], row["full"],
                                                 row["no_questions"], row["delta"]))
    lines += [
        "",
        "## The whole inventory, on the current build",
        "",
        "Means over the %d rotations. A category that M5 counts is marked."
        % len(artifact["rotations"]),
        "",
        "| Category | `FULL` | `NO_QUESTIONS` | Change | Counted by M5 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in artifact["decomposition"]:
        lines.append("| %s | %s | %s | %+0.3f | %s |"
                     % (row["category"], row["full_mean"], row["no_questions_mean"],
                        row["delta_mean"], "yes" if row["counted_by_m5"] else "no"))
    lines += [
        "",
        "## Gates",
        "",
        "| Gate | Result |",
        "| --- | --- |",
    ]
    for name, ok in artifact["gates"].items():
        lines.append("| %s | %s |" % (name, "pass" if ok else "FAIL"))
    lines += [
        "",
        "## What the label means",
        "",
        "- `BOOKKEEPING` — the belief count does not move. The P3 reversal lives in the "
        "categories the question layer feeds, so it is a property of the composite measure.",
        "- `BELIEFS_RISE` — removing the layer adds beliefs. The next step is a mechanism "
        "test on the experiment-result feedback channel, not a capability claim.",
        "- `BELIEFS_FALL` — the layer protects the belief population. The same mechanism test "
        "follows, with the opposite sign.",
        "- `INCONCLUSIVE` or `VOID` — no decision.",
        "",
        "## Scope",
        "",
        "One stimulus (`%s`), one family. The eight rotations are eight phase offsets of one "
        "stream, so the result is about phase sensitivity on this stimulus, not about a world "
        "family. The ablation is an in-process subclass, not a shipped build (rule 31). The "
        "belief count says how many beliefs the organism formed, not whether they are right; "
        "no held-out score is computed here." % artifact["world"],
        "",
    ]
    return "\n".join(lines)


# ==================================================================
# The runner
# ==================================================================

def measure(workers: int = 2) -> int:
    cells = [(arm, rotation, False) for arm in ARMS for rotation in ROTATIONS]
    cells += [(arm, REPLICATE_ROTATION, True) for arm in ARMS]
    todo = [cell for cell in cells
            if not part_path(cell[0], cell[1], cell[2]).exists()]
    for arm, rotation, replicate in cells:
        if (arm, rotation, replicate) not in todo:
            print("cached", cell_name(arm, rotation, replicate), flush=True)
    if not todo:
        return 0

    if workers <= 1:
        for arm, rotation, replicate in todo:
            cell = run_cell(arm, rotation, CYCLES, replicate)
            write_part(cell)
            print("ran", cell_name(arm, rotation, replicate),
                  cell["counts"], "%ss" % cell["seconds"], flush=True)
        return 0

    from concurrent.futures import ProcessPoolExecutor, as_completed
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(run_cell, arm, rotation, CYCLES, replicate): (arm, rotation, replicate)
                   for arm, rotation, replicate in todo}
        for future in as_completed(futures):
            cell = future.result()
            write_part(cell)
            print("ran", cell_name(cell["arm"], cell["rotation"], cell["replicate"]),
                  cell["counts"], "%ss" % cell["seconds"], flush=True)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--measure", action="store_true")
    group.add_argument("--finish", action="store_true")
    group.add_argument("--render", action="store_true")
    group.add_argument("--check", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args(argv)

    if args.measure:
        return measure(args.workers)
    if args.finish:
        artifact = finish()
        print("%s: primary mean %s [%s, %s], floor %s"
              % (artifact["label"], artifact["primary"]["mean"],
                 artifact["primary"]["low"], artifact["primary"]["high"],
                 artifact["floor"]["floor"]))
        return 0
    if args.render:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        page = render(artifact)
        if "{" in page or "}" in page:
            raise SystemExit("the page contains a brace; refusing to write it")
        DOC.write_text(page, encoding="utf-8")
        print("rendered %s" % DOC.name)
        return 0

    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    problems = validate(artifact)
    text = PREREG.read_text(encoding="utf-8")
    if "Addendum A — 2026-12-14" not in text:
        problems.append("the preregistration has no Addendum A")
    if artifact["label"] not in LABELS:
        problems.append("the label is not frozen")
    if artifact["label"] not in DOC.read_text(encoding="utf-8"):
        problems.append("the page does not name the artifact's label")
    if problems:
        raise SystemExit("FAIL: " + "; ".join(problems))
    print("p3 belief replication: %s" % artifact["label"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

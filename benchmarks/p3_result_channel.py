"""S3 -- does the belief rise pass through the experiment-result channel?

Addendum A of the P3 protocol licenses a mechanism test after `BELIEFS_RISE`:
removing question generation raised the belief count by +1.375 on `lattice_L1`,
and the next question is where those beliefs come from.

The first thing this harness measures is that the channel is **not reached** on
the path that produced that number: `SleepService.run()` selects experiments and
never executes them, so no `experiment_result` row is ever written by the daemon,
by the force-matrix campaign, by Phase K or by S2.  The only caller in the
package is `ActiveInquiry.step_and_sleep()` (`organica/environment.py:216`).

So the block has two parts, both frozen in
`docs/P3-RESULT-CHANNEL-PREREGISTRATION.md` (2026-12-14):

  1. the reachability fact, measured on the S2 configuration; and
  2. a live-channel contrast: the harness calls the engine's own
     `execute_experiments()` once per cycle, as `ActiveInquiry` does, and each
     treatment closes one of the channel's two routes.

    python -m benchmarks.p3_result_channel --measure --workers 3
    python -m benchmarks.p3_result_channel --finish
    python -m benchmarks.p3_result_channel --render
    python -m benchmarks.p3_result_channel --check

The treatments are in-process subclasses (rule 31): no engine file is edited.
"""

from __future__ import annotations

import argparse
import hashlib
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
from benchmarks.force_matrix import NoQuestionsService   # noqa: E402

PARTS = ROOT / "docs" / "p3_result_channel" / "parts"
ARTIFACT = ROOT / "docs" / "p3_result_channel.json"
DOC = ROOT / "docs" / "P3-RESULT-CHANNEL.md"
PREREG = ROOT / "docs" / "P3-RESULT-CHANNEL-PREREGISTRATION.md"
S2_PARTS = ROOT / "docs" / "p3_belief_replication" / "parts"

REFERENCE = "NO_QUESTIONS"
LIVE = "NO_QUESTIONS_EXECUTES"
STORE_ARM = "NO_QUESTIONS_EXECUTES_NO_EVENTS"
PROMOTION_ARM = "NO_QUESTIONS_EXECUTES_NO_PROMOTION"
ARMS = (REFERENCE, LIVE, STORE_ARM, PROMOTION_ARM)
EXECUTES = {REFERENCE: False, LIVE: True, STORE_ARM: True, PROMOTION_ARM: True}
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
LABELS = ("CHANNEL_ADDS_BELIEFS", "CHANNEL_COSTS_BELIEFS", "CHANNEL_INERT",
          "CHANNEL_SPLIT", "INCONCLUSIVE", "VOID")
CLASSES = ("ADDS", "COSTS", "NONE", "UNRESOLVED")
ENDPOINT = "distinct beliefs ever formed by cycle %d" % CYCLES


# ==================================================================
# The treatments. One route each; nothing else changes.
# ==================================================================

class NoResultEventsMemory(MemoryService):
    """Memory that does not write `experiment_result` rows.

    The store is attempted exactly as before and counted, so the cell can show
    that the intervention happened rather than assume it (rule 22, corollary).
    Every other event type is written by the parent unchanged.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.result_rows_attempted = 0
        self.result_rows_dropped = 0

    def store(self, content, event_type="observe", source="env"):
        if event_type == "experiment_result":
            self.result_rows_attempted += 1
            self.result_rows_dropped += 1
            return None
        return super().store(content, event_type=event_type, source=source)


class NoPromotionService(NoQuestionsService):
    """`NO_QUESTIONS` that does not store what the result handler writes.

    The `experiment_result` row is still written.  The three handler writes --
    hypothesis update, question closure, dream-to-hypothesis promotion -- all go
    through `_store_single_candidate`, so the flag set around
    `execute_experiments` drops exactly those and nothing else.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._handling_results = False
        self.handler_writes_dropped = 0

    def execute_experiments(self, *args, **kwargs):
        self._handling_results = True
        try:
            return super().execute_experiments(*args, **kwargs)
        finally:
            self._handling_results = False

    def _store_single_candidate(self, candidate):
        if getattr(self, "_handling_results", False):
            self.handler_writes_dropped += 1
            return None
        return super()._store_single_candidate(candidate)


MEMORY_FOR = {
    REFERENCE: MemoryService,
    LIVE: MemoryService,
    STORE_ARM: NoResultEventsMemory,
    PROMOTION_ARM: MemoryService,
}

SERVICE_FOR = {
    REFERENCE: NoQuestionsService,
    LIVE: NoQuestionsService,
    STORE_ARM: NoQuestionsService,
    PROMOTION_ARM: NoPromotionService,
}


# ==================================================================
# The stimulus
# ==================================================================

def base_stream() -> list[str]:
    designs = lattice_designs(NEUTRAL_HUB, NEUTRAL_PETALS)
    return lattice_stream(designs[STIMULUS_DESIGN]["triangles"])


def rotated(events: list[str], rotation: int) -> list[str]:
    """A phase offset of the same experience."""
    if not 0 <= rotation < len(events):
        raise ValueError("rotation out of range")
    return events[rotation:] + events[:rotation]


def expected_event_rows() -> int:
    """Bootstrap stream plus the cycle events. One `event` row per stored text."""
    return len(base_stream()) + CYCLES * EVENTS_PER_CYCLE


# ==================================================================
# One cell
# ==================================================================

def store_counts(memory) -> dict:
    """A readback of the events table, not a counter the harness kept."""
    rows = memory._conn.execute(
        "SELECT event_type, COUNT(*) FROM events GROUP BY event_type").fetchall()
    return {row[0]: row[1] for row in rows}


def run_cell(arm: str, rotation: int, cycles: int = CYCLES,
             replicate: bool = False) -> dict:
    events = rotated(base_stream(), rotation)
    db = temp_db("p3res_%s_%d%s.db" % (arm, rotation, "_rep" if replicate else ""))
    db.unlink(missing_ok=True)
    memory = MEMORY_FOR[arm](db_path=str(db))
    service = SERVICE_FOR[arm](memory)
    if hasattr(service, "_rng"):
        service._rng.seed(ENGINE_SEED)

    first_seen: dict[str, dict[str, int]] = {name: {} for name in CATEGORIES}
    live_beliefs: list[int] = []
    live_theories: list[int] = []
    question_cycles = 0
    executed = 0
    t0 = time.time()
    try:
        for text in events:
            memory.store(text, event_type="event", source="seed:bootstrap")
        for cycle in range(cycles):
            start = (cycle * EVENTS_PER_CYCLE) % len(events)
            for text in events[start:start + EVENTS_PER_CYCLE]:
                memory.store(text, event_type="event", source="cycle:%d" % cycle)
            report = service.run_sleep_cycle()
            if EXECUTES[arm]:
                # The engine's own execution path, called as
                # ActiveInquiry.step_and_sleep() calls it.
                executed += len(service.execute_experiments(
                    experiments=list(report.experiments)))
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
        rows = store_counts(memory)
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
        "executes": EXECUTES[arm],
        "cycles": cycles,
        "engine_seed": ENGINE_SEED,
        "stimulus": WORLD,
        "stimulus_design": STIMULUS_DESIGN,
        "counts": counts,
        "first_reach_cycle": first_reach,
        "m5_total": m5_total,
        "live_beliefs_tail_min": min(live_beliefs[-max(1, cycles // 10):]),
        "live_theories_tail_min": min(live_theories[-max(1, cycles // 10):]),
        "question_cycles": question_cycles,
        "experiments_executed": executed,
        "stored_rows": rows,
        "result_rows_attempted": int(getattr(memory, "result_rows_attempted", 0)),
        "result_rows_dropped": int(getattr(memory, "result_rows_dropped", 0)),
        "handler_writes_dropped": int(getattr(service, "handler_writes_dropped", 0)),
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
            for replicate in ((False, True) if rotation == REPLICATE_ROTATION else (False,)):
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

def contrast(cells: list[dict], treatment: str, base: str = LIVE) -> list[dict]:
    """Paired treatment minus base, over the rotations."""
    index = {(c["arm"], c["rotation"], c["replicate"]): c for c in cells}
    rows = []
    for rotation in ROTATIONS:
        before = index[(base, rotation, False)]["counts"]["beliefs"]
        after = index[(treatment, rotation, False)]["counts"]["beliefs"]
        rows.append({"rotation": rotation, "base": before, "treatment": after,
                     "delta": after - before})
    return rows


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
    index = {(c["arm"], c["rotation"], c["replicate"]): c for c in cells}
    per_arm = {}
    for arm in ARMS:
        first = index[(arm, REPLICATE_ROTATION, False)]["counts"]["beliefs"]
        second = index[(arm, REPLICATE_ROTATION, True)]["counts"]["beliefs"]
        per_arm[arm] = {"first": first, "second": second,
                        "difference": abs(first - second)}
    largest = max(ITEM_FLOOR, max(row["difference"] for row in per_arm.values()))
    return {"per_arm": per_arm, "largest_difference": largest, "floor": largest,
            "rule": "larger of one item and the maximum absolute replicate difference"}


def s2_reference() -> dict:
    """S2's own NO_QUESTIONS belief counts, read from its parts."""
    out = {}
    for rotation in ROTATIONS:
        path = S2_PARTS / ("NO_QUESTIONS_r%d.json" % rotation)
        if not path.exists():
            raise SystemExit("missing S2 reference part %s" % path.name)
        out[rotation] = json.loads(path.read_text(encoding="utf-8"))["counts"]["beliefs"]
    return out


def gates_for(cells: list[dict], floor: dict | None = None) -> dict:
    floor = floor or floor_from_replicates(cells)
    index = {(c["arm"], c["rotation"], c["replicate"]): c for c in cells}
    filled = all((arm, rotation, False) in index for arm in ARMS for rotation in ROTATIONS)
    reference = [index[(REFERENCE, r, False)] for r in ROTATIONS]
    live = [index[(LIVE, r, False)] for r in ROTATIONS]
    store = [index[(STORE_ARM, r, False)] for r in ROTATIONS]
    promotion = [index[(PROMOTION_ARM, r, False)] for r in ROTATIONS]

    intervention = (
        all(cell["experiments_executed"] == 0
            and cell["stored_rows"].get("experiment_result", 0) == 0
            and cell["result_rows_attempted"] == 0
            and cell["handler_writes_dropped"] == 0
            for cell in reference)
        and all(cell["experiments_executed"] > 0
                and cell["stored_rows"].get("experiment_result", 0) > 0
                for cell in live + promotion)
        and all(cell["experiments_executed"] > 0
                and cell["result_rows_attempted"] > 0
                and cell["stored_rows"].get("experiment_result", 0) == 0
                and cell["result_rows_dropped"] == cell["result_rows_attempted"]
                for cell in store)
        and all(cell["handler_writes_dropped"] > 0 for cell in promotion)
    )

    expected = expected_event_rows()
    single_variable = (all(cell["stored_rows"].get("event", 0) == expected for cell in cells)
                       and all(cell["counts"]["questions"] == 0 for cell in cells)
                       and all(cell["question_cycles"] == 0 for cell in cells))

    rotation_live = (len({cell["counts"]["beliefs"] for cell in cells}) > 1
                     and all(cell["live_beliefs_tail_min"] > 0 for cell in cells)
                     and all(cell["live_theories_tail_min"] > 0 for cell in cells))

    reference_counts = s2_reference()
    reproduced = all(index[(REFERENCE, r, False)]["counts"]["beliefs"]
                     == reference_counts[r] for r in ROTATIONS)

    floor_measurable = all((arm, REPLICATE_ROTATION, True) in index for arm in ARMS)

    endpoint = all(
        cell["m5_total"] == sum(cell["counts"][name] for name in M5_CATEGORIES)
        for cell in cells
    )
    return {
        "G1_intervention_live": bool(intervention),
        "G2_single_variable": bool(single_variable),
        "G3_rotation_live": bool(rotation_live),
        "G4_reference_reproduced": bool(filled and reproduced),
        "G5_floor_measurable": bool(floor_measurable),
        "G6_endpoint_is_the_claim": bool(endpoint),
    }


def classify(interval: dict, floor: dict) -> str:
    f = floor["floor"]
    low, high = interval["low"], interval["high"]
    if low is None or high is None:
        return "UNRESOLVED"
    if low > f:
        return "COSTS"
    if high < -f:
        return "ADDS"
    if low >= -f and high <= f:
        return "NONE"
    return "UNRESOLVED"


def label_for(gates: dict, classes: dict) -> str:
    if not all(gates.values()):
        return "VOID"
    if set(classes.values()) == {"NONE"}:
        return "CHANNEL_INERT"
    routes = {classes["store"], classes["promotion"]}
    if "ADDS" in routes and "COSTS" not in routes:
        return "CHANNEL_ADDS_BELIEFS"
    if "COSTS" in routes and "ADDS" not in routes:
        return "CHANNEL_COSTS_BELIEFS"
    if "COSTS" in routes and "ADDS" in routes:
        return "CHANNEL_SPLIT"
    return "INCONCLUSIVE"


def prereg_sha256() -> str:
    return hashlib.sha256(PREREG.read_bytes()).hexdigest()


# ==================================================================
# The artifact
# ==================================================================

CONTRASTS = (
    ("dose", LIVE, REFERENCE, "making the result channel live"),
    ("store", STORE_ARM, LIVE, "the experiment_result event row"),
    ("promotion", PROMOTION_ARM, LIVE, "the result handler's candidate writes"),
)


def build() -> dict:
    cells = load_parts()
    floor = floor_from_replicates(cells)
    gates = gates_for(cells, floor)
    contrasts = {}
    classes = {}
    for name, treatment, base, route in CONTRASTS:
        rows = contrast(cells, treatment, base)
        interval = bootstrap_interval([row["delta"] for row in rows])
        klass = classify(interval, floor)
        classes[name] = klass
        contrasts[name] = {
            "route": route,
            "base": base,
            "treatment": treatment,
            "pairs": rows,
            "interval": interval,
            "class": klass,
            "sign": {
                "higher": sum(1 for row in rows if row["delta"] > 0),
                "lower": sum(1 for row in rows if row["delta"] < 0),
                "equal": sum(1 for row in rows if row["delta"] == 0),
            },
        }

    reference = [c for c in cells if c["arm"] == REFERENCE and not c["replicate"]]
    reference_counts = s2_reference()
    reachability = {
        "arm": REFERENCE,
        "experiments_executed": [c["experiments_executed"] for c in
                                 sorted(reference, key=lambda c: c["rotation"])],
        "experiment_result_rows": [c["stored_rows"].get("experiment_result", 0) for c in
                                   sorted(reference, key=lambda c: c["rotation"])],
        "reached": any(c["stored_rows"].get("experiment_result", 0) > 0 for c in reference),
        "why": ("SleepService.run() selects experiments (sleep.py:347) and never calls "
                "execute_experiments(); the only caller is "
                "organica/environment.py:216, which the daemon does not use."),
    }
    reproduction = {
        "source": "docs/p3_belief_replication.json",
        "rotation_beliefs": [c["counts"]["beliefs"] for c in
                             sorted(reference, key=lambda c: c["rotation"])],
        "s2_beliefs": [reference_counts[r] for r in ROTATIONS],
    }
    reproduction["equal"] = reproduction["rotation_beliefs"] == reproduction["s2_beliefs"]

    decomposition = []
    for name in CATEGORIES:
        row = {"category": name, "counted_by_m5": name in M5_CATEGORIES}
        for arm in ARMS:
            row[arm] = round(statistics.fmean(
                [c["counts"][name] for c in cells
                 if c["arm"] == arm and not c["replicate"]]), 3)
        decomposition.append(row)

    return {
        "question": "Does the belief rise pass through the experiment-result channel?",
        "protocol": "docs/P3-RESULT-CHANNEL-PREREGISTRATION.md",
        "protocol_frozen": "2026-12-14",
        "prereg_sha256": prereg_sha256(),
        "world": WORLD,
        "stimulus_design": STIMULUS_DESIGN,
        "arms": list(ARMS),
        "reference": REFERENCE,
        "live": LIVE,
        "rotations": list(ROTATIONS),
        "cycles": CYCLES,
        "engine_seed": ENGINE_SEED,
        "primary_measure": ENDPOINT,
        "decision_level": DECISION_LEVEL,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "floor": floor,
        "gates": gates,
        "reachability": reachability,
        "contrasts": contrasts,
        "s2_reproduction": reproduction,
        "decomposition": decomposition,
        "label": label_for(gates, classes),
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
    if artifact.get("cells") != cells:
        found.append("the artifact's per-cell facts do not equal the parts")
    if artifact.get("prereg_sha256") != prereg_sha256():
        found.append("the preregistration changed after the block ran")
    classes = {}
    for name, treatment, base, _route in CONTRASTS:
        rows = contrast(cells, treatment, base)
        interval = bootstrap_interval([row["delta"] for row in rows])
        recorded = (artifact.get("contrasts") or {}).get(name) or {}
        classes[name] = classify(interval, floor)
        if recorded.get("pairs") != rows:
            found.append("the %s contrast does not match the parts" % name)
        if recorded.get("interval") != interval:
            found.append("the %s interval does not match its own pairs" % name)
        if recorded.get("class") != classes[name]:
            found.append("the %s class is not the one its interval implies" % name)
    if artifact.get("label") != label_for(gates, classes):
        found.append("the artifact's label is not the one its cells imply")
    if artifact.get("label") not in LABELS:
        found.append("label %r is not one of the frozen labels" % artifact.get("label"))
    if artifact.get("primary_measure") != ENDPOINT:
        found.append("the endpoint is not the belief count")
    if artifact.get("rotations") != list(ROTATIONS):
        found.append("the artifact's rotations are not the frozen block")
    if artifact.get("cycles") != CYCLES:
        found.append("the artifact's horizon is not %d" % CYCLES)
    reach = artifact.get("reachability") or {}
    if reach.get("reached") != any(
            value > 0 for value in reach.get("experiment_result_rows") or []):
        found.append("the reachability record contradicts its own row counts")
    reproduction = artifact.get("s2_reproduction") or {}
    if reproduction.get("equal") != bool(gates["G4_reference_reproduced"]):
        found.append("the S2 reproduction record contradicts its own gate")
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
    floor = artifact["floor"]["floor"]
    dose = artifact["contrasts"]["dose"]
    store = artifact["contrasts"]["store"]
    promotion = artifact["contrasts"]["promotion"]
    reach = artifact["reachability"]
    lines = [
        "# Does the belief rise pass through the experiment-result channel? — result",
        "",
        "Generated from `docs/p3_result_channel.json` by "
        "`python -m benchmarks.p3_result_channel --render`. Do not edit by hand.",
        "",
        "Protocol: `docs/P3-RESULT-CHANNEL-PREREGISTRATION.md` (frozen 2026-12-14). "
        "World: `%s`, design `%s`, %d cycles, %d rotations, engine seed `%d`."
        % (artifact["world"], artifact["stimulus_design"], artifact["cycles"],
           len(artifact["rotations"]), artifact["engine_seed"]),
        "",
        "**Label: `%s`**" % artifact["label"],
        "",
        "## The channel is not reached on the shipped path",
        "",
        "In the `%s` configuration — the one that produced `BELIEFS_RISE` — the cells "
        "executed **%d** experiments and stored **%d** `experiment_result` rows over "
        "the %d rotations."
        % (reach["arm"], sum(reach["experiments_executed"]),
           sum(reach["experiment_result_rows"]), len(artifact["rotations"])),
        "",
        "%s" % reach["why"],
        "",
        "So no result row can be part of the +1.375 measured in S2. The live arms below "
        "ask what the channel would do if it were entered.",
        "",
        "## The contrasts",
        "",
        "Paired over the %d rotations, %.0f%% percentile bootstrap, %d replicates, floor "
        "**%s** item(s). A `COSTS` class means closing the route raises the belief count, "
        "so the route lowers it; `ADDS` means closing the route lowers the count, so the "
        "route adds beliefs."
        % (dose["interval"]["n"], 100 * artifact["decision_level"],
           artifact["bootstrap_replicates"], floor),
        "",
        "| Contrast | Base → treatment | Mean | Interval | Class | Higher / lower / equal |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for key, label in (("dose", "dose"), ("store", "event route"),
                       ("promotion", "handler route")):
        row = artifact["contrasts"][key]
        lines.append("| %s | `%s` → `%s` | %s | [%s, %s] | `%s` | %d / %d / %d |"
                     % (label, row["base"], row["treatment"], row["interval"]["mean"],
                        row["interval"]["low"], row["interval"]["high"], row["class"],
                        row["sign"]["higher"], row["sign"]["lower"], row["sign"]["equal"]))
    lines += [
        "",
        "## Beliefs per rotation",
        "",
        "| Rotation | `NO_QUESTIONS` | live channel | no events | no handler writes |",
        "| --- | --- | --- | --- | --- |",
    ]
    by_rot = {row["rotation"]: row for row in dose["pairs"]}
    store_rows = {row["rotation"]: row for row in store["pairs"]}
    promotion_rows = {row["rotation"]: row for row in promotion["pairs"]}
    for rotation in artifact["rotations"]:
        lines.append("| %d | %d | %d | %d | %d |"
                     % (rotation, by_rot[rotation]["base"], by_rot[rotation]["treatment"],
                        store_rows[rotation]["treatment"],
                        promotion_rows[rotation]["treatment"]))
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
        "## The inventory, by arm",
        "",
        "Means over the 8 rotations. A category that M5 counts is marked, but M5 is not "
        "scored here.",
        "",
        "| Category | `NO_QUESTIONS` | live | no events | no handler writes | Counted by M5 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in artifact["decomposition"]:
        lines.append("| %s | %s | %s | %s | %s | %s |"
                     % (row["category"], row[REFERENCE], row[LIVE], row[STORE_ARM],
                        row[PROMOTION_ARM],
                        "yes" if row["counted_by_m5"] else "no"))
    lines += [
        "",
        "## S2 reproduction",
        "",
        "`NO_QUESTIONS` belief counts in this block: %s."
        % ", ".join(str(v) for v in artifact["s2_reproduction"]["rotation_beliefs"]),
        "",
        "S2's own cells: %s."
        % ", ".join(str(v) for v in artifact["s2_reproduction"]["s2_beliefs"]),
        "",
        "The two lists are equal, so this block runs the S2 reference, not a new arm."
        if artifact["s2_reproduction"]["equal"] else
        "The two lists differ, so the block is not the S2 reference and G4 fails.",
        "",
        "## What the label means",
        "",
        "- `CHANNEL_ADDS_BELIEFS` — the result feedback adds beliefs when it is live. The "
        "next step is a versioned engine hypothesis, tested on the shipped build, not a "
        "measure change.",
        "- `CHANNEL_COSTS_BELIEFS` — the result feedback lowers the belief count when it is "
        "live. The next test is the sign of the result, not its presence.",
        "- `CHANNEL_INERT` — making the channel live changes nothing and closing either "
        "route changes nothing. The next build is on the dream and investigation supply.",
        "- `CHANNEL_SPLIT` — the two routes disagree in sign. The next arm closes both, and "
        "no engine claim is licensed.",
        "- `INCONCLUSIVE` or `VOID` — no decision.",
        "",
        "## Scope",
        "",
        "One stimulus (`%s`), one family, one engine build. The eight rotations are phase "
        "offsets of one stream, so this is phase sensitivity on this stimulus, not a world "
        "family. The treatments are in-process subclasses and the live arms call one engine "
        "method once per cycle; this is not the shipped organism (rule 31). In a "
        "no-questions arm every experiment's expected outcomes are the strings "
        "`validated` and `refuted`, which the world never contains, so every live result "
        "is `refuted` and the validated path — including dream-to-hypothesis promotion — is "
        "not measured here. A belief count says how many beliefs were formed, not whether "
        "they are right; no held-out score is computed, and the two routes are closed one "
        "at a time."
        % artifact["world"],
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
        futures = {pool.submit(run_cell, arm, rotation, CYCLES, replicate):
                   (arm, rotation, replicate)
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
        print("%s: dose %s, store %s, promotion %s"
              % (artifact["label"], artifact["contrasts"]["dose"]["interval"],
                 artifact["contrasts"]["store"]["interval"],
                 artifact["contrasts"]["promotion"]["interval"]))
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
    if artifact["label"] not in DOC.read_text(encoding="utf-8"):
        problems.append("the page does not name the artifact's label")
    if problems:
        raise SystemExit("FAIL: " + "; ".join(problems))
    print("p3 result channel: %s" % artifact["label"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

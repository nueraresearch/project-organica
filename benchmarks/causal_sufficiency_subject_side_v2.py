"""Subject-side causal-sufficiency experiment V2 for Organica.

Pre-registration:
    docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION-V2.md

V2 adds a qualification stage on the theory-bearing `L1_hub1_t3_disjoint`
stimulus (G0) before any primary cell runs, splits G4 into seed variation,
belief liveness and theory-layer reachability, and uses the retained predictor
at the cycle-110 removal boundary as the primary endpoint.  Cycle 200 is the
late time-course point only.

It does not change any engine file.  It uses scratch databases only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from organica.branch_streams import (  # noqa: E402
    NEUTRAL_HUB,
    NEUTRAL_PETALS,
    lattice_designs,
    lattice_stream,
)
from organica.memory import MemoryService  # noqa: E402
from organica.sleep import SleepService  # noqa: E402
from organica.streams import EVENTS_PER_CYCLE as QUAL_EVENTS_PER_CYCLE  # noqa: E402
from benchmarks.acquisition_compositional import (  # noqa: E402
    generate_compositional_world,
    PHASE_ACQUISITION,
    PHASE_TRANSFER,
)
from benchmarks.functional_utility_transfer_experiment import (  # noqa: E402
    _base_rates,
    _organica_prob,
    _tuned_bigram,
    _indices,
    _evaluate,
    _make_scratch_db,
)

FULL_CYCLES = PHASE_TRANSFER[1]  # 200
REMOVAL_CYCLE = PHASE_ACQUISITION[1]  # 110
PRIMARY_CYCLE = REMOVAL_CYCLE

PRIMARY_SEEDS = (20350101, 20350102, 20350103, 20350104, 20350105)
QUALIFICATION_SEEDS = (20350106, 20350107, 20350108, 20350109, 20350110)
ARMS = ("control", "intervention", "sham")
REPLICATE_SEED = 20350101

BOOTSTRAP_REPLICATES = 10000
BOOTSTRAP_SEED = 20261217
FLOOR_RESOLUTION = 1e-6

QUALIFICATION_DESIGN = "L1_hub1_t3_disjoint"
QUALIFICATION_EVENTS = 216
QUALIFICATION_BLOCK_REPEAT = 4
QUALIFICATION_REPEATS = 6

ENDPOINT = "transfer_split_log_loss_cycle_110"
RESIDUAL_STATE = (
    "temporal edges removed for the removed tag; co-occurrence counts, "
    "tag-frequency counts, and event rows retained"
)

GRANT_DOC = (REPO / "docs" /
             "AUTHORISATION-CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md")
PREREG_DOC = (REPO / "docs" /
              "CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION-V2.md")
ARTIFACT = REPO / "docs" / "causal_sufficiency_subject_side_v2.json"
PARTS_DIR = REPO / "docs" / "causal_sufficiency_subject_side_v2" / "parts"
QUALIFICATION_DIR = PARTS_DIR / "qualification"
PRIMARY_DIR = PARTS_DIR / "primary"
PAGE = REPO / "docs" / "CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md"


# ---------------------------------------------------------------------------
# Grant and pre-registration identity
# ---------------------------------------------------------------------------

def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def _prereg_sha256() -> str:
    return hashlib.sha256(PREREG_DOC.read_bytes()).hexdigest()


def _grant_problem() -> str | None:
    if not PREREG_DOC.exists():
        return "missing pre-registration %s" % PREREG_DOC
    if not GRANT_DOC.exists():
        return "missing grant document %s" % GRANT_DOC
    text = GRANT_DOC.read_text(encoding="utf-8")
    if PREREG_DOC.name not in text:
        return "grant document does not name %s" % PREREG_DOC.name
    if _prereg_sha256() not in text:
        return "grant document does not record the pre-registration SHA-256"
    return None


def _grant_present() -> bool:
    return _grant_problem() is None


# ---------------------------------------------------------------------------
# Shared organism helpers
# ---------------------------------------------------------------------------

def _train_range(world: dict, mem: MemoryService, sleep: SleepService,
                 start_cycle: int, end_cycle: int):
    events = world["events"]
    trainable = world["trainable"]
    events_per_cycle = world["config"]["events_per_cycle"]
    last_report = None
    for cycle in range(start_cycle, end_cycle):
        mem.current_cycle = cycle
        for j in range(events_per_cycle):
            idx = cycle * events_per_cycle + j
            if idx >= len(events):
                break
            if not trainable[idx]:
                continue
            mem.store(events[idx], event_type="observe", source="env")
        last_report = sleep.run_sleep_cycle()
    return last_report


def _outgoing_count(mem: MemoryService, tag: str | None) -> int:
    if tag is None:
        return 0
    row = mem._conn.execute(
        "SELECT COUNT(*) FROM precedes WHERE tag_from = ?", (tag,)
    ).fetchone()
    return int(row[0])


def _remove_outgoing(mem: MemoryService, tag: str) -> int:
    cur = mem._conn.execute(
        "DELETE FROM precedes WHERE tag_from = ?", (tag,)
    )
    mem._conn.commit()
    return cur.rowcount


def _target_and_sham(world: dict) -> tuple[str, str, str, str]:
    held_tags = sorted(world["held_cell_tags"])
    target = held_tags[0]
    held = world["held_cell"]  # e.g. "p0q1"
    p = 1 - int(held[1])
    q = 1 - int(held[3])
    opp_cell = f"p{p}q{q}"
    opp_tags = sorted(world["cell_tags"][opp_cell])
    sham = opp_tags[0]
    if sham == target:
        vocab = sorted(set(t for e in world["events"] for t in e.split()))
        for t in vocab:
            if t != target:
                sham = t
                break
        opp_cell = world["tag_to_cell"].get(sham, "unknown")
    return target, sham, held, opp_cell


# ---------------------------------------------------------------------------
# Qualification stage (G0)
# ---------------------------------------------------------------------------

def qualification_stream() -> list[str]:
    designs = lattice_designs(NEUTRAL_HUB, NEUTRAL_PETALS)
    events = lattice_stream(
        designs[QUALIFICATION_DESIGN]["triangles"],
        block_repeat=QUALIFICATION_BLOCK_REPEAT,
        repeats=QUALIFICATION_REPEATS,
    )
    if len(events) != QUALIFICATION_EVENTS:
        raise ValueError(
            "qualification stream has %d events, expected %d"
            % (len(events), QUALIFICATION_EVENTS))
    return events


def rotated(events: list[str], rotation: int) -> list[str]:
    if not 0 <= rotation < len(events):
        raise ValueError("rotation out of range")
    return events[rotation:] + events[:rotation]


def _qualification_seed_pass(part: dict[str, Any]) -> bool:
    values = (
        part.get("live_beliefs_cycle_110"),
        part.get("live_theories_cycle_110"),
        part.get("live_beliefs_cycle_200"),
        part.get("live_theories_cycle_200"),
    )
    return all(
        isinstance(value, int) and not isinstance(value, bool) and value >= 1
        for value in values)


def _qualification_digest(qualification: dict[str, Any]) -> str:
    payload = {
        "seeds": qualification["seeds"],
        "stimulus_design": qualification["stimulus_design"],
        "stimulus_events": qualification["stimulus_events"],
        "cycle_110": qualification["cycle_110"],
        "final_cycle": qualification["final_cycle"],
        "passed": qualification["passed"],
        "rows": qualification["rows"],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _min_int_or_none(values: list[Any]) -> int | None:
    if not values or not all(
            isinstance(value, int) and not isinstance(value, bool)
            for value in values):
        return None
    return min(values)


def run_qualification_seed(seed: int, rotation: int,
                           cycles: int = FULL_CYCLES) -> dict[str, Any]:
    if seed not in QUALIFICATION_SEEDS:
        raise ValueError("seed %s is not a V2 qualification seed" % seed)
    if rotation != QUALIFICATION_SEEDS.index(seed):
        raise ValueError(
            "qualification seed %s requires rotation %s, got %s"
            % (seed, QUALIFICATION_SEEDS.index(seed), rotation))
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the V2 protocol fixes cycles at %d, got %s"
            % (FULL_CYCLES, cycles))
    events = rotated(qualification_stream(), rotation)
    db_path = _make_scratch_db("causal_subject_v2_q")
    mem = MemoryService(str(db_path))
    sleep = SleepService(mem)
    boundary = min(REMOVAL_CYCLE, cycles)
    live_110 = None
    final_report = None
    try:
        # Mirror the P3 belief-replication cell: pre-store the stream, then
        # ingest one cycle of events per sleep cycle.
        for text in events:
            mem.store(text, event_type="event", source="seed:bootstrap")
        for cycle in range(cycles):
            start = (cycle * QUAL_EVENTS_PER_CYCLE) % len(events)
            for text in events[start:start + QUAL_EVENTS_PER_CYCLE]:
                mem.store(text, event_type="event", source="cycle:%d" % cycle)
            report = sleep.run_sleep_cycle()
            final_report = report
            if cycle + 1 == boundary:
                live_110 = (len(report.hypotheses), len(report.theories))
        if live_110 is None:
            live_110 = (len(final_report.hypotheses), len(final_report.theories))
        live_200 = (len(final_report.hypotheses), len(final_report.theories))
    finally:
        mem.close()

    result = {
        "ok": True,
        "kind": "causal_sufficiency_subject_side_v2_qualification",
        "seed": seed,
        "rotation": rotation,
        "cycles": cycles,
        "stimulus_design": QUALIFICATION_DESIGN,
        "stimulus_events": len(events),
        "events_per_cycle": QUAL_EVENTS_PER_CYCLE,
        "bootstrap_store": True,
        "prereg_sha256": _prereg_sha256(),
        "live_beliefs_cycle_110": int(live_110[0]),
        "live_theories_cycle_110": int(live_110[1]),
        "live_beliefs_cycle_200": int(live_200[0]),
        "live_theories_cycle_200": int(live_200[1]),
    }
    result["pass"] = _qualification_seed_pass(result)
    return result


def _qualification_part_path(seed: int) -> Path:
    return QUALIFICATION_DIR / f"seed_{seed}.json"


def _write_qualification_part(data: dict[str, Any]) -> Path:
    from benchmarks import engine_stamp

    QUALIFICATION_DIR.mkdir(parents=True, exist_ok=True)
    part = engine_stamp.stamp(dict(data))
    path = _qualification_part_path(data["seed"])
    with path.open("w", encoding="utf-8") as handle:
        json.dump(part, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return path


def _load_qualification_parts() -> dict[int, dict[str, Any]]:
    parts: dict[int, dict[str, Any]] = {}
    if not QUALIFICATION_DIR.exists():
        return parts
    for path in sorted(QUALIFICATION_DIR.glob("seed_*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        parts[int(data["seed"])] = data
    return parts


def evaluate_qualification(parts: dict[int, dict[str, Any]],
                           cycles: int = FULL_CYCLES) -> dict[str, Any]:
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the V2 protocol fixes cycles at %d, got %r"
            % (FULL_CYCLES, cycles))
    rows: list[dict[str, Any]] = []
    missing: list[int] = []
    for seed in QUALIFICATION_SEEDS:
        rotation = QUALIFICATION_SEEDS.index(seed)
        part = parts.get(seed)
        if part is None:
            missing.append(seed)
            rows.append({
                "seed": seed,
                "rotation": rotation,
                "present": False,
                "pass": False,
                "live_beliefs_cycle_110": None,
                "live_theories_cycle_110": None,
                "live_beliefs_cycle_200": None,
                "live_theories_cycle_200": None,
            })
            continue
        if part.get("prereg_sha256") != _prereg_sha256():
            raise ValueError(
                "qualification part seed %s prereg_sha256 does not match "
                "the pre-registration" % seed)
        if part.get("cycles") != cycles:
            raise ValueError(
                "qualification part seed %s has cycles %r, expected %s"
                % (seed, part.get("cycles"), cycles))
        if part.get("rotation") != rotation:
            raise ValueError(
                "qualification part seed %s has rotation %r, expected %s"
                % (seed, part.get("rotation"), rotation))
        if part.get("stimulus_design") != QUALIFICATION_DESIGN:
            raise ValueError(
                "qualification part seed %s has stimulus_design %r, "
                "expected %r" % (seed, part.get("stimulus_design"),
                                 QUALIFICATION_DESIGN))
        if part.get("stimulus_events") != QUALIFICATION_EVENTS:
            raise ValueError(
                "qualification part seed %s has stimulus_events %r, "
                "expected %s" % (seed, part.get("stimulus_events"),
                                 QUALIFICATION_EVENTS))
        if part.get("events_per_cycle") != QUAL_EVENTS_PER_CYCLE:
            raise ValueError(
                "qualification part seed %s has events_per_cycle %r, "
                "expected %s" % (seed, part.get("events_per_cycle"),
                                 QUAL_EVENTS_PER_CYCLE))
        rows.append({
            "seed": seed,
            "rotation": rotation,
            "present": True,
            "live_beliefs_cycle_110": part.get("live_beliefs_cycle_110"),
            "live_theories_cycle_110": part.get("live_theories_cycle_110"),
            "live_beliefs_cycle_200": part.get("live_beliefs_cycle_200"),
            "live_theories_cycle_200": part.get("live_theories_cycle_200"),
            "pass": bool(_qualification_seed_pass(part)),
        })
    passed = (not missing) and all(row["pass"] for row in rows)
    return {
        "seeds": list(QUALIFICATION_SEEDS),
        "stimulus_design": QUALIFICATION_DESIGN,
        "stimulus_events": QUALIFICATION_EVENTS,
        "cycle_110": PRIMARY_CYCLE,
        "final_cycle": cycles,
        "rule": (
            "every qualification seed has at least one live belief and at "
            "least one live theory at both cycle 110 and cycle 200"),
        "passed": bool(passed),
        "missing_seeds": missing,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# Primary stage
# ---------------------------------------------------------------------------

def _run_primary_arm(world: dict, cycles: int, remove_tag: str | None,
                     target: str, sham: str, vocab: list[str],
                     base_rates: dict[str, float],
                     transfer_contexts: list[str],
                     transfer_observations: list[str],
                     baseline_transfer: dict[str, Any]) -> dict[str, Any]:
    db_path = _make_scratch_db("causal_subject_v2")
    mem = MemoryService(str(db_path))
    sleep = SleepService(mem)

    removal_cycle = min(REMOVAL_CYCLE, cycles)
    formation_report = _train_range(world, mem, sleep, 0, removal_cycle)

    before_target = _outgoing_count(mem, target)
    before_sham = _outgoing_count(mem, sham)

    removed_count = 0
    if remove_tag is not None:
        removed_count = _remove_outgoing(mem, remove_tag)

    post_target = _outgoing_count(mem, target)
    post_sham = _outgoing_count(mem, sham)

    # Primary endpoint: the retained predictor at the cycle-110 boundary,
    # immediately after removal and before any continuation.
    primary_org_prob = _organica_prob(mem, vocab, base_rates)
    primary_organica = _evaluate(primary_org_prob, transfer_contexts,
                                 transfer_observations, vocab)

    if removal_cycle < cycles:
        last_report = _train_range(world, mem, sleep, removal_cycle, cycles)
    else:
        last_report = formation_report

    final_org_prob = _organica_prob(mem, vocab, base_rates)
    final_organica = _evaluate(final_org_prob, transfer_contexts,
                               transfer_observations, vocab)

    final_target = _outgoing_count(mem, target)
    final_sham = _outgoing_count(mem, sham)

    obs_rows = mem._conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'observe' "
        "AND source = 'env'"
    ).fetchone()[0]
    total_rows = mem._conn.execute(
        "SELECT COUNT(*) FROM events").fetchone()[0]

    live_beliefs_110 = (
        len(formation_report.hypotheses) if formation_report is not None else 0)
    live_theories_110 = (
        len(formation_report.theories) if formation_report is not None else 0)
    live_beliefs_200 = (
        len(last_report.hypotheses) if last_report is not None else 0)
    live_theories_200 = (
        len(last_report.theories) if last_report is not None else 0)
    last_cycle = last_report.cycle if last_report is not None else None

    mem.close()

    return {
        "ok": True,
        "database": str(db_path),
        "remove_tag": remove_tag,
        "edges_removed": int(removed_count),
        "edge_counts": {
            "target": {"before": before_target,
                       "post_removal": post_target,
                       "final": final_target},
            "sham": {"before": before_sham,
                     "post_removal": post_sham,
                     "final": final_sham},
        },
        "rows": {
            "observe_env": int(obs_rows),
            "events_total": int(total_rows),
        },
        "primary_transfer": {
            "organica": primary_organica,
            "baseline": baseline_transfer,
            "margin_baseline_minus_organica": (
                round(baseline_transfer["log_loss"]
                      - primary_organica["log_loss"], 6)
                if (baseline_transfer["log_loss"] is not None
                    and primary_organica["log_loss"] is not None) else None),
        },
        "transfer": {
            "organica": final_organica,
            "baseline": baseline_transfer,
            "margin_baseline_minus_organica": (
                round(baseline_transfer["log_loss"]
                      - final_organica["log_loss"], 6)
                if (baseline_transfer["log_loss"] is not None
                    and final_organica["log_loss"] is not None) else None),
        },
        "live_beliefs_cycle_110": int(live_beliefs_110),
        "live_theories_cycle_110": int(live_theories_110),
        "live_beliefs_cycle_200": int(live_beliefs_200),
        "live_theories_cycle_200": int(live_theories_200),
        "last_cycle": last_cycle,
        "primary_cycle": PRIMARY_CYCLE,
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
    }


def run_primary_seed(seed: int, cycles: int = FULL_CYCLES,
                     replicate: bool = False) -> dict[str, Any]:
    if seed not in PRIMARY_SEEDS:
        raise ValueError("seed %s is not a V2 primary seed" % seed)
    if replicate and seed != REPLICATE_SEED:
        raise ValueError("the V2 replicate seed is %s" % REPLICATE_SEED)
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the V2 protocol fixes cycles at %d, got %s"
            % (FULL_CYCLES, cycles))
    world = generate_compositional_world(seed=seed, cycles=cycles)

    target, sham, held_cell, opp_cell = _target_and_sham(world)
    vocab = sorted(set(tag for event in world["events"]
                       for tag in event.split()))

    formation_cycles = min(cycles, PHASE_ACQUISITION[1])
    events_per_cycle = world["config"]["events_per_cycle"]
    formation_end = formation_cycles * events_per_cycle
    formation_rows = [world["events"][i] for i in range(formation_end)
                      if world["trainable"][i]]
    base_rates = _base_rates(formation_rows, vocab)
    baseline_prob, baseline_info = _tuned_bigram(formation_rows, vocab)

    transfer_start, transfer_end = PHASE_TRANSFER
    transfer_indices = _indices(world, transfer_start,
                                min(transfer_end, cycles))
    transfer_contexts = [world["events"][i - 1] for i in transfer_indices]
    transfer_observations = [world["events"][i] for i in transfer_indices]
    baseline_transfer = _evaluate(baseline_prob, transfer_contexts,
                                  transfer_observations, vocab)

    arms_result: dict[str, Any] = {}
    for arm in ARMS:
        remove_tag = None
        if arm == "intervention":
            remove_tag = target
        elif arm == "sham":
            remove_tag = sham
        arms_result[arm] = _run_primary_arm(
            world, cycles, remove_tag, target, sham, vocab, base_rates,
            transfer_contexts, transfer_observations, baseline_transfer,
        )

    c_ll = arms_result["control"]["primary_transfer"]["organica"]["log_loss"]
    i_ll = arms_result["intervention"]["primary_transfer"]["organica"]["log_loss"]
    s_ll = arms_result["sham"]["primary_transfer"]["organica"]["log_loss"]
    causal_delta = (round(i_ll - c_ll, 6)
                    if (i_ll is not None and c_ll is not None) else None)
    sham_delta = (round(s_ll - c_ll, 6)
                  if (s_ll is not None and c_ll is not None) else None)
    contrast_c = (round(causal_delta - sham_delta, 6)
                  if (causal_delta is not None and sham_delta is not None)
                  else None)

    lc_ll = arms_result["control"]["transfer"]["organica"]["log_loss"]
    li_ll = arms_result["intervention"]["transfer"]["organica"]["log_loss"]
    ls_ll = arms_result["sham"]["transfer"]["organica"]["log_loss"]
    late_causal_delta = (round(li_ll - lc_ll, 6)
                         if (li_ll is not None and lc_ll is not None) else None)
    late_sham_delta = (round(ls_ll - lc_ll, 6)
                       if (ls_ll is not None and lc_ll is not None) else None)

    return {
        "ok": True,
        "seed": seed,
        "cycles": cycles,
        "replicate": bool(replicate),
        "target_tag": target,
        "sham_tag": sham,
        "target_cell": world["tag_to_cell"].get(target),
        "sham_cell": world["tag_to_cell"].get(sham),
        "held_cell": held_cell,
        "opposite_cell": opp_cell,
        "vocabulary_size": len(vocab),
        "baseline": baseline_info,
        "prereg_sha256": _prereg_sha256(),
        "arms": arms_result,
        "causal_delta": causal_delta,
        "sham_delta": sham_delta,
        "contrast_c": contrast_c,
        "late_causal_delta": late_causal_delta,
        "late_sham_delta": late_sham_delta,
        "primary_cycle": PRIMARY_CYCLE,
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
    }


def _primary_part_path(seed: int, arm: str, replicate: bool) -> Path:
    suffix = "__replicate" if replicate else ""
    return PRIMARY_DIR / f"seed_{seed}__{arm}{suffix}.json"


def _write_primary_part(seed_data: dict[str, Any], arm: str,
                        qualification_digest: str) -> Path:
    from benchmarks import engine_stamp

    PRIMARY_DIR.mkdir(parents=True, exist_ok=True)
    part = {
        "kind": "causal_sufficiency_subject_side_v2_primary_cell",
        "seed": seed_data["seed"],
        "arm": arm,
        "replicate": seed_data["replicate"],
        "cycles": seed_data["cycles"],
        "target_tag": seed_data["target_tag"],
        "sham_tag": seed_data["sham_tag"],
        "target_cell": seed_data["target_cell"],
        "sham_cell": seed_data["sham_cell"],
        "held_cell": seed_data["held_cell"],
        "opposite_cell": seed_data["opposite_cell"],
        "prereg_sha256": seed_data["prereg_sha256"],
        "qualification_passed": True,
        "qualification_digest": qualification_digest,
        "arm_result": seed_data["arms"][arm],
    }
    part = engine_stamp.stamp(part)
    path = _primary_part_path(seed_data["seed"], arm,
                              seed_data["replicate"])
    with path.open("w", encoding="utf-8") as handle:
        json.dump(part, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return path


def _load_primary_parts() -> dict[tuple[int, str, bool], dict[str, Any]]:
    parts: dict[tuple[int, str, bool], dict[str, Any]] = {}
    if not PRIMARY_DIR.exists():
        return parts
    for path in sorted(PRIMARY_DIR.glob("seed_*__*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        key = (int(data["seed"]), str(data["arm"]), bool(data["replicate"]))
        parts[key] = data
    return parts


# ---------------------------------------------------------------------------
# Statistics, gates, artifact and page
# ---------------------------------------------------------------------------

def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        raise ValueError("empty values")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (len(sorted_values) - 1) * pct / 100.0
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return sorted_values[lo]
    frac = rank - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


def _bootstrap_ci(values: list[float],
                  replicates: int = BOOTSTRAP_REPLICATES,
                  seed: int = BOOTSTRAP_SEED) -> dict[str, Any]:
    rng = random.Random(seed)
    n = len(values)
    means: list[float] = []
    for _ in range(replicates):
        draw = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(draw) / n)
    means.sort()
    return {
        "n_values": n,
        "replicates": replicates,
        "seed": seed,
        "mean": round(sum(values) / n, 6),
        "lo": round(_percentile(means, 2.5), 6),
        "hi": round(_percentile(means, 97.5), 6),
    }


def _time_course_class(early_causal: float | None,
                       late_causal: float | None) -> str:
    if early_causal is None or late_causal is None:
        return "NO_INITIAL_EFFECT"
    if early_causal <= 0:
        return "NO_INITIAL_EFFECT"
    if abs(late_causal) < 0.5 * abs(early_causal):
        return "REGENERATED"
    return "PERSISTENT_EFFECT"


def _contrast_class(lo: float, hi: float, floor: float) -> str:
    if lo > floor:
        return "CAUSALLY_SUFFICIENT"
    if hi < -floor:
        return "SHAM_LARGER"
    if lo >= -floor and hi <= floor:
        return "NOT_SUFFICIENT"
    return "UNRESOLVED"


def _block_label(gates: dict[str, Any], contrast_class: str) -> str:
    if not all(g["pass"] for g in gates.values()):
        return "VOID"
    mapping = {
        "CAUSALLY_SUFFICIENT": "SUBJECT_SIDE_SUFFICIENT",
        "SHAM_LARGER": "SUBJECT_SIDE_NOT_SUFFICIENT",
        "NOT_SUFFICIENT": "SUBJECT_SIDE_INERT",
        "UNRESOLVED": "INCONCLUSIVE",
    }
    return mapping[contrast_class]


def _primary_part_problems(part: dict[str, Any], seed: int, arm: str,
                           replicate: bool, expected_sha: str,
                           expected_cycles: int,
                           expected_digest: str | None) -> list[str]:
    label = "seed %s arm %s%s" % (
        seed, arm, " (replicate)" if replicate else "")
    problems: list[str] = []
    if part.get("seed") != seed:
        problems.append("part %s seed does not match" % label)
    if part.get("arm") != arm:
        problems.append("part %s arm does not match" % label)
    if bool(part.get("replicate")) != replicate:
        problems.append("part %s replicate flag does not match" % label)
    if part.get("prereg_sha256") != expected_sha:
        problems.append(
            "part %s prereg_sha256 does not match the pre-registration"
            % label)
    if part.get("cycles") != expected_cycles:
        problems.append("part %s cycles do not match the artifact" % label)
    if part.get("qualification_passed") is not True:
        problems.append(
            "part %s qualification_passed is not true" % label)
    if expected_digest is not None and (
            part.get("qualification_digest") != expected_digest):
        problems.append(
            "part %s qualification_digest does not match the qualification"
            % label)
    return problems


def evaluate_block(qual_parts: dict[int, dict[str, Any]],
                   primary_parts: dict[tuple[int, str, bool], dict[str, Any]],
                   cycles: int = FULL_CYCLES) -> dict[str, Any]:
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the V2 protocol fixes cycles at %d, got %r"
            % (FULL_CYCLES, cycles))
    unexpected_qual = sorted(
        set(qual_parts) - set(QUALIFICATION_SEEDS))
    if unexpected_qual:
        raise ValueError(
            "unexpected qualification part seeds %s" % unexpected_qual)
    qualification = evaluate_qualification(qual_parts, cycles=cycles)
    if qualification["missing_seeds"]:
        raise ValueError(
            "missing qualification part for seeds %s"
            % qualification["missing_seeds"])
    qualification_digest = _qualification_digest(qualification)
    expected_sha = _prereg_sha256()
    allowed_primary = {
        (seed, arm, False) for seed in PRIMARY_SEEDS for arm in ARMS
    } | {
        (REPLICATE_SEED, arm, True) for arm in ARMS
    }
    unexpected_primary = sorted(
        key for key in primary_parts if key not in allowed_primary)
    if unexpected_primary:
        raise ValueError(
            "unexpected primary parts %s" % unexpected_primary)

    base = {
        "kind": "causal_sufficiency_subject_side_v2",
        "prereg": _rel(PREREG_DOC),
        "prereg_sha256": expected_sha,
        "grant": _rel(GRANT_DOC),
        "seeds": list(PRIMARY_SEEDS),
        "qualification_seeds": list(QUALIFICATION_SEEDS),
        "arms": list(ARMS),
        "cycles": cycles,
        "removal_cycle": REMOVAL_CYCLE,
        "primary_cycle": PRIMARY_CYCLE,
        "transfer_split": list(PHASE_TRANSFER),
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
        "qualification": qualification,
        "qualification_digest": qualification_digest,
    }

    g0_details = qualification["rows"]
    if not qualification["passed"]:
        if primary_parts:
            raise ValueError(
                "primary parts present while qualification did not pass")
        return {
            **base,
            "status": "QUALIFICATION_FAILED",
            "gates": {
                "G0_qualification_theory_layer_live": {
                    "pass": False,
                    "qualification_passed": False,
                    "details": g0_details,
                },
            },
            "block_label": None,
            "message": (
                "G0 qualification failed; no primary cell was run and no "
                "primary label was produced."),
        }

    if not primary_parts:
        return {
            **base,
            "status": "QUALIFICATION_PASSED",
            "gates": {
                "G0_qualification_theory_layer_live": {
                    "pass": True,
                    "qualification_passed": True,
                    "details": g0_details,
                },
            },
            "block_label": None,
            "message": (
                "G0 qualification passed; no primary cell has run and no "
                "primary label was produced."),
        }

    metadata_fields = (
        "target_tag", "sham_tag", "target_cell", "sham_cell",
        "held_cell", "opposite_cell")
    stimulus_metadata: dict[int, dict[str, dict[str, Any]]] = {}
    seed_rows = []
    for seed in PRIMARY_SEEDS:
        arms: dict[str, dict[str, Any]] = {}
        for arm in ARMS:
            key = (seed, arm, False)
            if key not in primary_parts:
                raise ValueError(f"missing primary part {key}")
            part_problems = _primary_part_problems(
                primary_parts[key], seed, arm, False, expected_sha, cycles,
                qualification_digest)
            if part_problems:
                raise ValueError("; ".join(part_problems))
            arms[arm] = primary_parts[key]
        stimulus_metadata[seed] = {
            arm: {field: arms[arm].get(field) for field in metadata_fields}
            for arm in ARMS}
        for arm in ARMS:
            key = (REPLICATE_SEED, arm, True)
            if key in primary_parts:
                part_problems = _primary_part_problems(
                    primary_parts[key], REPLICATE_SEED, arm, True,
                    expected_sha, cycles, qualification_digest)
                if part_problems:
                    raise ValueError("; ".join(part_problems))

        c_ll = arms["control"]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        i_ll = arms["intervention"]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        s_ll = arms["sham"]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        lc_ll = arms["control"]["arm_result"]["transfer"]["organica"]["log_loss"]
        li_ll = arms["intervention"]["arm_result"]["transfer"]["organica"]["log_loss"]
        ls_ll = arms["sham"]["arm_result"]["transfer"]["organica"]["log_loss"]
        causal_delta = (round(i_ll - c_ll, 6)
                        if (i_ll is not None and c_ll is not None) else None)
        sham_delta = (round(s_ll - c_ll, 6)
                      if (s_ll is not None and c_ll is not None) else None)
        contrast_c = (round(causal_delta - sham_delta, 6)
                      if (causal_delta is not None and sham_delta is not None)
                      else None)
        late_causal = (round(li_ll - lc_ll, 6)
                       if (li_ll is not None and lc_ll is not None) else None)
        late_sham = (round(ls_ll - lc_ll, 6)
                     if (ls_ll is not None and lc_ll is not None) else None)
        meta = arms["control"]
        seed_rows.append({
            "seed": seed,
            "target_tag": meta["target_tag"],
            "sham_tag": meta["sham_tag"],
            "target_cell": meta["target_cell"],
            "sham_cell": meta["sham_cell"],
            "held_cell": meta["held_cell"],
            "opposite_cell": meta["opposite_cell"],
            "log_loss_control": c_ll,
            "log_loss_intervention": i_ll,
            "log_loss_sham": s_ll,
            "late_log_loss_control": lc_ll,
            "late_log_loss_intervention": li_ll,
            "late_log_loss_sham": ls_ll,
            "causal_delta": causal_delta,
            "sham_delta": sham_delta,
            "contrast_c": contrast_c,
            "late_causal_delta": late_causal,
            "late_sham_delta": late_sham,
            "edges_removed": arms["intervention"]["arm_result"]["edges_removed"],
            "live_beliefs": {
                arm: {
                    "cycle_110": arms[arm]["arm_result"]["live_beliefs_cycle_110"],
                    "cycle_200": arms[arm]["arm_result"]["live_beliefs_cycle_200"],
                }
                for arm in ARMS
            },
            "live_theories": {
                arm: {
                    "cycle_110": arms[arm]["arm_result"]["live_theories_cycle_110"],
                    "cycle_200": arms[arm]["arm_result"]["live_theories_cycle_200"],
                }
                for arm in ARMS
            },
            "arms": {arm: arms[arm]["arm_result"] for arm in ARMS},
        })

    # ---- G1 intervention_fired ----
    g1_details = []
    for row in seed_rows:
        arm_results = row["arms"]
        ok = True
        for arm in ARMS:
            ec = arm_results[arm]["edge_counts"]
            if arm == "control":
                ok = ok and ec["target"]["before"] == ec["target"]["post_removal"]
                ok = ok and ec["sham"]["before"] == ec["sham"]["post_removal"]
            elif arm == "intervention":
                ok = ok and ec["target"]["post_removal"] == 0
                ok = ok and ec["target"]["before"] > 0
                ok = ok and arm_results[arm]["edges_removed"] == ec["target"]["before"]
                ok = ok and ec["sham"]["before"] == ec["sham"]["post_removal"]
            elif arm == "sham":
                ok = ok and ec["sham"]["post_removal"] == 0
                ok = ok and ec["sham"]["before"] > 0
                ok = ok and arm_results[arm]["edges_removed"] == ec["sham"]["before"]
                ok = ok and ec["target"]["before"] == ec["target"]["post_removal"]
        g1_details.append({
            "seed": row["seed"],
            "pass": bool(ok),
            "control_target_before": arm_results["control"]["edge_counts"]["target"]["before"],
            "control_target_post": arm_results["control"]["edge_counts"]["target"]["post_removal"],
            "intervention_target_before": arm_results["intervention"]["edge_counts"]["target"]["before"],
            "intervention_target_post": arm_results["intervention"]["edge_counts"]["target"]["post_removal"],
            "sham_target_before": arm_results["sham"]["edge_counts"]["target"]["before"],
            "sham_target_post": arm_results["sham"]["edge_counts"]["target"]["post_removal"],
            "intervention_sham_before": arm_results["intervention"]["edge_counts"]["sham"]["before"],
            "intervention_sham_post": arm_results["intervention"]["edge_counts"]["sham"]["post_removal"],
            "sham_sham_before": arm_results["sham"]["edge_counts"]["sham"]["before"],
            "sham_sham_post": arm_results["sham"]["edge_counts"]["sham"]["post_removal"],
        })
    g1_pass = all(d["pass"] for d in g1_details)

    # ---- G2 single_variable ----
    g2_details = []
    for row in seed_rows:
        counts = {arm: row["arms"][arm]["rows"]["observe_env"] for arm in ARMS}
        total = {arm: row["arms"][arm]["rows"]["events_total"] for arm in ARMS}
        same = (len(set(counts.values())) == 1
                and all(isinstance(value, int)
                        and not isinstance(value, bool) and value > 0
                        for value in counts.values()))
        meta = stimulus_metadata[row["seed"]]
        same_metadata = all(
            meta[arm][field] is not None
            and meta[arm][field] == meta["control"][field]
            for arm in ARMS for field in metadata_fields)
        g2_details.append({
            "seed": row["seed"], "pass": bool(same and same_metadata),
            "observe_env": counts, "events_total": total,
            "same_stimulus_metadata": bool(same_metadata),
        })
    g2_pass = all(d["pass"] for d in g2_details)

    # ---- G3 target_sham_distinct ----
    g3_details = []
    for row in seed_rows:
        distinct = (
            row["target_tag"] != row["sham_tag"]
            and row["target_cell"] is not None
            and row["sham_cell"] is not None
            and row["target_cell"] != row["sham_cell"])
        g3_details.append({
            "seed": row["seed"], "pass": bool(distinct),
            "target_tag": row["target_tag"], "sham_tag": row["sham_tag"],
            "target_cell": row["target_cell"], "sham_cell": row["sham_cell"],
        })
    g3_pass = all(d["pass"] for d in g3_details)

    # ---- G4a seeds_vary ----
    causal_values = [row["causal_delta"] for row in seed_rows]
    complete_causal = (
        len(causal_values) == len(seed_rows)
        and all(value is not None for value in causal_values))
    varies = complete_causal and len(set(causal_values)) > 1
    g4a_pass = bool(varies)

    # ---- G4b beliefs_live ----
    belief_ok = all(
        isinstance(row["live_beliefs"][arm]["cycle_110"], int)
        and row["live_beliefs"][arm]["cycle_110"] >= 1
        and isinstance(row["live_beliefs"][arm]["cycle_200"], int)
        and row["live_beliefs"][arm]["cycle_200"] >= 1
        for row in seed_rows for arm in ARMS)
    belief_values = [
        row["live_beliefs"][arm][cycle]
        for row in seed_rows for arm in ARMS
        for cycle in ("cycle_110", "cycle_200")]
    g4b_pass = bool(belief_ok)

    # ---- G4c theory_layer_reachable ----
    primary_theories_110 = [
        row["live_theories"][arm]["cycle_110"]
        for row in seed_rows for arm in ARMS]
    primary_theories_200 = [
        row["live_theories"][arm]["cycle_200"]
        for row in seed_rows for arm in ARMS]
    g4c_pass = bool(qualification["passed"])

    # ---- G5 floor_measurable ----
    replicate_rows = []
    rep_diffs: list[float] = []
    rep_present = True
    for arm in ARMS:
        key = (REPLICATE_SEED, arm, True)
        if key not in primary_parts:
            rep_present = False
            replicate_rows.append({"arm": arm, "present": False})
            continue
        rep_ll = primary_parts[key]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        pri_ll = primary_parts[(REPLICATE_SEED, arm, False)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        diff = (abs(rep_ll - pri_ll)
                if (rep_ll is not None and pri_ll is not None) else None)
        if diff is not None:
            rep_diffs.append(diff)
        replicate_rows.append({
            "arm": arm, "present": True,
            "primary_log_loss": pri_ll,
            "replicate_log_loss": rep_ll,
            "abs_diff": round(diff, 12) if diff is not None else None,
        })
    delta_diff = None
    if rep_present:
        pri_c = primary_parts[(REPLICATE_SEED, "control", False)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        pri_i = primary_parts[(REPLICATE_SEED, "intervention", False)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        pri_s = primary_parts[(REPLICATE_SEED, "sham", False)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        rep_c = primary_parts[(REPLICATE_SEED, "control", True)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        rep_i = primary_parts[(REPLICATE_SEED, "intervention", True)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        rep_s = primary_parts[(REPLICATE_SEED, "sham", True)]["arm_result"]["primary_transfer"]["organica"]["log_loss"]
        pairs = [(pri_c, rep_c), (pri_i, rep_i), (pri_s, rep_s)]
        if all(value is not None for value in (pri_c, pri_i, rep_c, rep_i)):
            pairs.append((pri_i - pri_c, rep_i - rep_c))
        if all(value is not None for value in (pri_c, pri_s, rep_c, rep_s)):
            pairs.append((pri_s - pri_c, rep_s - rep_c))
        if all(value is not None for value in
               (pri_c, pri_i, pri_s, rep_c, rep_i, rep_s)):
            pairs.append(((pri_i - pri_c) - (pri_s - pri_c),
                          (rep_i - rep_c) - (rep_s - rep_c)))
        diffs = [abs(a - b) for a, b in pairs
                 if a is not None and b is not None]
        delta_diff = max(diffs) if diffs else None
    max_diff = max(
        rep_diffs + ([delta_diff] if delta_diff is not None else []),
        default=0.0)
    floor = max(FLOOR_RESOLUTION, max_diff)
    g5_pass = bool(rep_present and len(rep_diffs) == len(ARMS))

    # ---- G6 endpoint_is_the_claim ----
    endpoint_ok = (
        all(row["log_loss_control"] is not None
            and row["log_loss_intervention"] is not None
            and row["log_loss_sham"] is not None
            and row["causal_delta"] is not None
            and row["sham_delta"] is not None
            for row in seed_rows)
        and all(row["arms"][arm].get("endpoint") == ENDPOINT
                and row["arms"][arm].get("primary_cycle") == PRIMARY_CYCLE
                for row in seed_rows for arm in ARMS))
    g6_pass = bool(endpoint_ok)

    # ---- G7 residual_state_named ----
    g7_pass = all(
        row["arms"][arm].get("residual_state") == RESIDUAL_STATE
        for row in seed_rows for arm in ARMS)

    gates = {
        "G0_qualification_theory_layer_live": {
            "pass": bool(qualification["passed"]),
            "qualification_passed": bool(qualification["passed"]),
            "details": g0_details,
        },
        "G1_intervention_fired": {"pass": g1_pass, "details": g1_details},
        "G2_single_variable": {"pass": g2_pass, "details": g2_details},
        "G3_target_sham_distinct": {"pass": g3_pass, "details": g3_details},
        "G4a_seeds_vary": {
            "pass": g4a_pass,
            "complete_causal": bool(complete_causal),
            "varies": bool(varies),
            "causal_deltas": causal_values,
        },
        "G4b_beliefs_live": {
            "pass": g4b_pass,
            "live_ok": bool(belief_ok),
            "live_beliefs_min": _min_int_or_none(belief_values),
        },
        "G4c_theory_layer_reachable": {
            "pass": g4c_pass,
            "qualification_passed": bool(qualification["passed"]),
            "primary_live_theories_min_cycle_110": _min_int_or_none(
                primary_theories_110),
            "primary_live_theories_min_cycle_200": _min_int_or_none(
                primary_theories_200),
            "note": (
                "Primary-arm theory counts are descriptive; the primary "
                "compositional world is not theory-bearing.  Reachability is "
                "established by G0 on the qualification stimulus."),
        },
        "G5_floor_measurable": {
            "pass": g5_pass,
            "replicate_seed": REPLICATE_SEED,
            "replicates": replicate_rows,
            "largest_abs_replicate_diff": round(max_diff, 12),
            "floor_resolution": FLOOR_RESOLUTION,
            "floor": round(floor, 12),
        },
        "G6_endpoint_is_the_claim": {
            "pass": g6_pass,
            "endpoint": ENDPOINT,
            "primary_cycle": PRIMARY_CYCLE,
        },
        "G7_residual_state_named": {
            "pass": g7_pass,
            "residual_state": RESIDUAL_STATE,
        },
    }

    contrast_values = [row["contrast_c"] for row in seed_rows
                       if row["contrast_c"] is not None]
    if len(contrast_values) != len(seed_rows):
        contrast = {
            "values": contrast_values,
            "mean": None,
            "lo": None,
            "hi": None,
            "n_values": len(contrast_values),
            "replicates": BOOTSTRAP_REPLICATES,
            "seed": BOOTSTRAP_SEED,
        }
        contrast_class = "UNRESOLVED"
    else:
        contrast = _bootstrap_ci(contrast_values)
        contrast["values"] = contrast_values
        contrast_class = _contrast_class(
            contrast["lo"], contrast["hi"], floor)

    early_values = [row["causal_delta"] for row in seed_rows
                    if row["causal_delta"] is not None]
    late_values = [row["late_causal_delta"] for row in seed_rows
                   if row["late_causal_delta"] is not None]
    early_complete = len(early_values) == len(seed_rows)
    late_complete = len(late_values) == len(seed_rows)
    early_mean = (
        round(sum(early_values) / len(early_values), 6)
        if early_complete and early_values else None)
    late_mean = (
        round(sum(late_values) / len(late_values), 6)
        if late_complete and late_values else None)
    tc_class = _time_course_class(early_mean, late_mean)

    block_label = _block_label(gates, contrast_class)

    return {
        **base,
        "status": "RUN",
        "seed_rows": seed_rows,
        "gates": gates,
        "contrast_c": contrast,
        "contrast_class": contrast_class,
        "floor": round(floor, 12),
        "time_course": {
            "early_mean_causal_delta": early_mean,
            "late_mean_causal_delta": late_mean,
            "per_seed_early_causal_delta": [
                {"seed": row["seed"],
                 "early_causal_delta": row["causal_delta"]}
                for row in seed_rows],
            "per_seed_late_causal_delta": [
                {"seed": row["seed"],
                 "late_causal_delta": row["late_causal_delta"]}
                for row in seed_rows],
            "class": tc_class,
        },
        "block_label": block_label,
        "ambiguities": [
            "G2: 'same number of world observation rows' is read as the "
            "world observation rows ingested (event_type='observe', "
            "source='env'); total event rows include sleep-stored candidate "
            "payloads and are recorded descriptively, not gated.",
            "G5: '1 item' is read as one unit in the reported sixth decimal "
            "of log loss (1e-6 nats); the floor is max(1e-6, largest absolute "
            "replicate difference across primary-arm cycle-110 log losses "
            "and derived primary causal/sham deltas and contrast C).  The "
            "second-process requirement is a run-procedure rule; part fields "
            "record the replicate flag, not the process id.",
            "Time course: the early and late causal deltas used for the class "
            "are the means over the 5 primary seeds; per-seed values are "
            "recorded.  The primary contrast and block label use the "
            "cycle-110 endpoint only.",
            "Qualification: the cycle-110 measurement is taken after the "
            "sleep report for the 110th cycle and the final measurement after "
            "the 200th cycle.  The qualification cell mirrors "
            "benchmarks/p3_belief_replication.py: the stream is pre-stored as "
            "event rows and eight events are ingested per cycle.",
        ],
    }


def _render_qualification_table(artifact: dict[str, Any]) -> list[str]:
    lines = []
    lines.append("## Qualification (G0)")
    lines.append("")
    qualification = artifact["qualification"]
    lines.append("Stimulus: `%s`, %s events; rotations 0–4 for seeds %s." % (
        qualification.get("stimulus_design"),
        qualification.get("stimulus_events"),
        ", ".join("`%s`" % s for s in artifact["qualification_seeds"])))
    lines.append("")
    lines.append("| seed | rotation | beliefs c110 | theories c110 | beliefs c200 | theories c200 | pass |")
    lines.append("|---|---|---|---|---|---|---|")
    for row in artifact["qualification"]["rows"]:
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            row["seed"], row["rotation"],
            row["live_beliefs_cycle_110"], row["live_theories_cycle_110"],
            row["live_beliefs_cycle_200"], row["live_theories_cycle_200"],
            "PASS" if row["pass"] else "FAIL"))
    lines.append("")
    lines.append("- Qualification passed: **%s**." % (
        "yes" if artifact["qualification"]["passed"] else "no"))
    lines.append("")
    return lines


def _render_page(artifact: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Subject-Side Causal-Sufficiency V2 — Results")
    lines.append("")
    if artifact["status"] == "QUALIFICATION_FAILED":
        lines.append("**Status:** QUALIFICATION_FAILED. **Block label:** none — "
                     "G0 failed before any primary cell ran.")
    elif artifact["status"] == "QUALIFICATION_PASSED":
        lines.append("**Status:** QUALIFICATION_PASSED. **Block label:** none — "
                     "no primary cell has run.")
    else:
        lines.append("**Status:** RUN. **Block label:** `%s`." % (
            artifact["block_label"]))
    lines.append("")
    lines.append("Pre-registration: `%s` (SHA-256 `%s`)." % (
        artifact["prereg"], artifact["prereg_sha256"]))
    lines.append("Grant: `%s`." % artifact["grant"])
    lines.append("Engine: `%s` (`%s`, sha256 `%s`)." % (
        artifact.get("engine_version"), artifact.get("engine_commit"),
        artifact.get("engine_sha256")))
    lines.append("")
    lines.append("## Design")
    lines.append("")
    lines.append("- Primary seeds: %s." % ", ".join(
        "`%s`" % s for s in artifact["seeds"]))
    lines.append("- Qualification seeds: %s." % ", ".join(
        "`%s`" % s for s in artifact["qualification_seeds"]))
    lines.append("- Arms: %s; %s cycles each; removal at the cycle-%s boundary." % (
        ", ".join(artifact["arms"]), artifact["cycles"],
        artifact["removal_cycle"]))
    lines.append("- Primary evaluation split: cycles %s–%s; primary endpoint: "
                 "cycle-%s %s." % (
                     artifact["transfer_split"][0],
                     artifact["transfer_split"][1] - 1,
                     artifact["primary_cycle"], artifact["endpoint"]))
    lines.append("- Residual state: %s." % artifact["residual_state"])
    lines.append("")
    lines.extend(_render_qualification_table(artifact))

    if artifact["status"] in ("QUALIFICATION_FAILED", "QUALIFICATION_PASSED"):
        lines.append("## Result")
        lines.append("")
        if artifact["status"] == "QUALIFICATION_FAILED":
            lines.append("G0 failed. No primary cell ran. No primary label was "
                         "produced.")
        else:
            lines.append("G0 passed. No primary cell ran. No primary label was "
                         "produced.")
        lines.append("")
        lines.append("## Gates")
        lines.append("")
        g0 = artifact["gates"]["G0_qualification_theory_layer_live"]
        lines.append("| gate | pass | evidence |")
        lines.append("|---|---|---|")
        lines.append("| G0 qualification_theory_layer_live | %s | %s |" % (
            "PASS" if g0["pass"] else "FAIL",
            artifact["message"]))
        lines.append("")
        return "\n".join(lines) + "\n"

    lines.append("## Gates")
    lines.append("")
    lines.append("| gate | pass | evidence |")
    lines.append("|---|---|---|")
    gates = artifact["gates"]
    g0 = gates["G0_qualification_theory_layer_live"]
    lines.append("| G0 qualification_theory_layer_live | %s | qualification passed=%s; %d seeds checked |" % (
        "PASS" if g0["pass"] else "FAIL", g0["qualification_passed"],
        len(g0["details"])))
    g1 = gates["G1_intervention_fired"]
    g1_line = "; ".join(
        "seed %s: intervention target %s→%s, sham target %s→%s" % (
            d["seed"], d["intervention_target_before"],
            d["intervention_target_post"], d["sham_target_before"],
            d["sham_target_post"])
        for d in g1["details"])
    lines.append("| G1 intervention_fired | %s | %s |" % (
        "PASS" if g1["pass"] else "FAIL", g1_line))
    g2 = gates["G2_single_variable"]
    g2_line = "; ".join(
        "seed %s: %s" % (
            d["seed"],
            "/".join(str(d["observe_env"][a]) for a in ARMS))
        for d in g2["details"])
    lines.append("| G2 single_variable | %s | observe/env rows per seed (control/intervention/sham): %s |" % (
        "PASS" if g2["pass"] else "FAIL", g2_line))
    g3 = gates["G3_target_sham_distinct"]
    lines.append("| G3 target_sham_distinct | %s | %s |" % (
        "PASS" if g3["pass"] else "FAIL", "; ".join(
            "seed %s: %s (%s) vs %s (%s)" % (
                d["seed"], d["target_tag"], d["target_cell"],
                d["sham_tag"], d["sham_cell"]) for d in g3["details"])))
    g4a = gates["G4a_seeds_vary"]
    lines.append("| G4a seeds_vary | %s | causal deltas=%s; varies=%s |" % (
        "PASS" if g4a["pass"] else "FAIL", g4a["causal_deltas"],
        g4a["varies"]))
    g4b = gates["G4b_beliefs_live"]
    lines.append("| G4b beliefs_live | %s | all arms >=1 live belief at cycle 110 and 200=%s; min=%s |" % (
        "PASS" if g4b["pass"] else "FAIL", g4b["live_ok"],
        g4b["live_beliefs_min"]))
    g4c = gates["G4c_theory_layer_reachable"]
    lines.append("| G4c theory_layer_reachable | %s | G0 passed=%s; primary live theories min c110=%s, c200=%s (descriptive) |" % (
        "PASS" if g4c["pass"] else "FAIL", g4c["qualification_passed"],
        g4c["primary_live_theories_min_cycle_110"],
        g4c["primary_live_theories_min_cycle_200"]))
    g5 = gates["G5_floor_measurable"]
    rep_line = "; ".join(
        "%s diff %s" % (r["arm"], r["abs_diff"]) for r in g5["replicates"]
        if r.get("present"))
    lines.append("| G5 floor_measurable | %s | seed %s replicate: %s; largest diff %s; floor %s |" % (
        "PASS" if g5["pass"] else "FAIL", g5["replicate_seed"], rep_line,
        g5["largest_abs_replicate_diff"], g5["floor"]))
    g6 = gates["G6_endpoint_is_the_claim"]
    lines.append("| G6 endpoint_is_the_claim | %s | endpoint=%s at cycle %s |" % (
        "PASS" if g6["pass"] else "FAIL", g6["endpoint"],
        g6["primary_cycle"]))
    g7 = gates["G7_residual_state_named"]
    lines.append("| G7 residual_state_named | %s | %s |" % (
        "PASS" if g7["pass"] else "FAIL", g7["residual_state"]))
    lines.append("")
    lines.append("## Contrast C (causal vs sham at cycle 110, paired over 5 seeds)")
    lines.append("")
    lines.append("| seed | cycle-110 control | intervention | sham | causal delta | sham delta | C | cycle-200 causal delta | live beliefs c110/c200 (C/I/S) | live theories c110/c200 (C/I/S) |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for row in artifact["seed_rows"]:
        lb = "/".join(
            "%s,%s" % (row["live_beliefs"][a]["cycle_110"],
                       row["live_beliefs"][a]["cycle_200"])
            for a in ARMS)
        lt = "/".join(
            "%s,%s" % (row["live_theories"][a]["cycle_110"],
                       row["live_theories"][a]["cycle_200"])
            for a in ARMS)
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            row["seed"], row["log_loss_control"],
            row["log_loss_intervention"], row["log_loss_sham"],
            row["causal_delta"], row["sham_delta"], row["contrast_c"],
            row["late_causal_delta"], lb, lt))
    lines.append("")
    c = artifact["contrast_c"]
    lines.append("- C values: %s; mean %s; 95%% bootstrap [%s, %s] (%s replicates, seed %s)." % (
        c["values"], c["mean"], c["lo"], c["hi"],
        c.get("replicates", BOOTSTRAP_REPLICATES),
        c.get("seed", BOOTSTRAP_SEED)))
    lines.append("- Floor f: %s." % artifact["floor"])
    lines.append("- Contrast class: `%s`." % artifact["contrast_class"])
    lines.append("- Block label: `%s`." % artifact["block_label"])
    lines.append("")
    lines.append("## Time course")
    lines.append("")
    tc = artifact["time_course"]
    lines.append("- Early (cycle-110) mean causal delta: %s." % (
        tc["early_mean_causal_delta"]))
    lines.append("- Late (cycle-200) mean causal delta: %s." % (
        tc["late_mean_causal_delta"]))
    lines.append("- Time-course class: `%s`." % tc["class"])
    lines.append("")
    lines.append("## Interpretations recorded before reading the result")
    lines.append("")
    for note in artifact.get("ambiguities", []):
        lines.append("- %s" % note)
    lines.append("")
    lines.append("## Limits")
    lines.append("")
    lines.append("A positive result is an in-process direction, not a claim "
                 "about the shipped organism (pre-registration §14). The "
                 "experiment measures one world family, one engine build and "
                 "one qualification stimulus. Residual state (co-occurrence, "
                 "tag-frequency and event rows) is retained.")
    lines.append("")
    return "\n".join(lines)


def render_page(artifact: dict[str, Any]) -> None:
    PAGE.write_text(_render_page(artifact), encoding="utf-8")


def _write_artifact(artifact: dict[str, Any]) -> dict[str, Any]:
    from benchmarks import engine_stamp

    record = engine_stamp.stamp(artifact)
    ARTIFACT.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return record


def _compare_fields(artifact: dict[str, Any], recomputed: dict[str, Any],
                    fields: tuple[str, ...], problems: list[str]) -> None:
    for field in fields:
        if recomputed.get(field) != artifact.get(field):
            problems.append(
                "artifact %s does not match recomputed parts" % field)
    rec_gates = recomputed.get("gates")
    art_gates = artifact.get("gates")
    if isinstance(rec_gates, dict) and isinstance(art_gates, dict):
        if set(art_gates) != set(rec_gates):
            problems.append("artifact gates do not match recomputed gates")
        else:
            for name, gate in rec_gates.items():
                if art_gates[name].get("pass") != gate.get("pass"):
                    problems.append(
                        "gate %s pass does not match recomputed gate" % name)


def check() -> list[str]:
    problems: list[str] = []
    grant_problem = _grant_problem()
    if grant_problem:
        problems.append(grant_problem)
    if not PREREG_DOC.exists():
        problems.append("missing pre-registration %s" % PREREG_DOC)
        return problems
    expected_sha = _prereg_sha256()
    if not ARTIFACT.exists():
        problems.append("missing artifact %s" % ARTIFACT)
        return problems
    try:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    except Exception as exc:
        problems.append("could not read artifact: %s" % exc)
        return problems
    if not isinstance(artifact, dict):
        problems.append("artifact is not a JSON object")
        return problems
    if artifact.get("prereg_sha256") != expected_sha:
        problems.append(
            "artifact prereg_sha256 does not match the pre-registration")
    try:
        artifact_cycles = int(artifact.get("cycles", FULL_CYCLES))
    except (TypeError, ValueError):
        problems.append("artifact cycles are invalid")
        return problems
    if artifact_cycles != FULL_CYCLES:
        problems.append(
            "artifact cycles %s do not match the protocol (expected %s)"
            % (artifact_cycles, FULL_CYCLES))

    try:
        qual_parts = _load_qualification_parts()
    except Exception as exc:
        problems.append("could not load qualification parts: %s" % exc)
        qual_parts = {}
    try:
        primary_parts = _load_primary_parts()
    except Exception as exc:
        problems.append("could not load primary parts: %s" % exc)
        primary_parts = {}

    for seed in sorted(set(qual_parts) - set(QUALIFICATION_SEEDS)):
        problems.append("unexpected qualification part seed %s" % seed)
    for seed in QUALIFICATION_SEEDS:
        part = qual_parts.get(seed)
        if part is None:
            problems.append("missing qualification part seed %s" % seed)
            continue
        if not isinstance(part, dict):
            problems.append(
                "qualification part seed %s is not a JSON object" % seed)
            continue
        if part.get("prereg_sha256") != expected_sha:
            problems.append(
                "part qualification seed %s prereg_sha256 does not match "
                "the pre-registration" % seed)
        if part.get("cycles") != artifact_cycles:
            problems.append(
                "part qualification seed %s cycles do not match the artifact"
                % seed)
        if part.get("rotation") != QUALIFICATION_SEEDS.index(seed):
            problems.append(
                "part qualification seed %s rotation does not match the "
                "protocol" % seed)
        if part.get("stimulus_design") != QUALIFICATION_DESIGN:
            problems.append(
                "part qualification seed %s stimulus_design does not match "
                "the protocol" % seed)
        if part.get("stimulus_events") != QUALIFICATION_EVENTS:
            problems.append(
                "part qualification seed %s stimulus_events does not match "
                "the protocol" % seed)
        if part.get("events_per_cycle") != QUAL_EVENTS_PER_CYCLE:
            problems.append(
                "part qualification seed %s events_per_cycle does not match "
                "the protocol" % seed)
        if bool(part.get("pass")) != _qualification_seed_pass(part):
            problems.append(
                "part qualification seed %s pass does not match its live "
                "counts" % seed)

    qual_summary = None
    expected_digest = None
    try:
        qual_summary = evaluate_qualification(
            qual_parts, cycles=artifact_cycles)
        expected_digest = _qualification_digest(qual_summary)
    except Exception as exc:
        problems.append("could not evaluate qualification: %s" % exc)

    status = artifact.get("status")
    if status == "RUN":
        if qual_summary is not None and not qual_summary["passed"]:
            problems.append(
                "qualification (G0) did not pass before primary cells")
        for seed in PRIMARY_SEEDS:
            for arm in ARMS:
                key = (seed, arm, False)
                part = primary_parts.get(key)
                if part is None:
                    problems.append(
                        "missing primary part seed %s arm %s" % (seed, arm))
                    continue
                if not isinstance(part, dict):
                    problems.append(
                        "part seed %s arm %s is not a JSON object"
                        % (seed, arm))
                    continue
                problems.extend(_primary_part_problems(
                    part, seed, arm, False, expected_sha, artifact_cycles,
                    expected_digest))
        for arm in ARMS:
            key = (REPLICATE_SEED, arm, True)
            part = primary_parts.get(key)
            if part is None:
                problems.append(
                    "missing replicate part seed %s arm %s"
                    % (REPLICATE_SEED, arm))
                continue
            if not isinstance(part, dict):
                problems.append(
                    "part seed %s arm %s (replicate) is not a JSON object"
                    % (REPLICATE_SEED, arm))
                continue
            problems.extend(_primary_part_problems(
                part, REPLICATE_SEED, arm, True, expected_sha,
                artifact_cycles, expected_digest))
        allowed_primary = {
            (seed, arm, False) for seed in PRIMARY_SEEDS for arm in ARMS
        } | {
            (REPLICATE_SEED, arm, True) for arm in ARMS
        }
        for key in sorted(set(primary_parts) - allowed_primary):
            problems.append("unexpected primary part %s" % (key,))

        try:
            recomputed = evaluate_block(
                qual_parts, primary_parts, cycles=artifact_cycles)
            _compare_fields(
                artifact, recomputed,
                ("kind", "status", "prereg", "prereg_sha256", "grant",
                 "seeds", "qualification_seeds", "arms", "cycles",
                 "removal_cycle", "primary_cycle", "transfer_split",
                 "endpoint", "residual_state", "qualification",
                 "qualification_digest", "seed_rows", "gates",
                 "contrast_c", "contrast_class", "floor", "time_course",
                 "block_label", "ambiguities"),
                problems)
        except Exception as exc:
            problems.append("could not recompute block: %s" % exc)
    elif status == "QUALIFICATION_FAILED":
        if primary_parts:
            problems.append(
                "primary parts present despite failed qualification")
        if artifact.get("block_label") is not None:
            problems.append(
                "artifact has a block label despite failed qualification")
        if qual_summary is not None and qual_summary["passed"]:
            problems.append(
                "artifact records a qualification failure but the "
                "qualification parts pass")
        if qual_summary is not None:
            try:
                recomputed = evaluate_block(
                    qual_parts, {}, cycles=artifact_cycles)
                _compare_fields(
                    artifact, recomputed,
                    ("kind", "status", "prereg", "prereg_sha256", "grant",
                     "seeds", "qualification_seeds", "arms", "cycles",
                     "removal_cycle", "primary_cycle", "transfer_split",
                     "endpoint", "residual_state", "qualification",
                     "qualification_digest", "gates", "block_label",
                     "message"),
                    problems)
            except Exception as exc:
                problems.append("could not recompute block: %s" % exc)
    elif status == "QUALIFICATION_PASSED":
        if primary_parts:
            problems.append(
                "primary parts present despite qualification-only artifact")
        if artifact.get("block_label") is not None:
            problems.append(
                "artifact has a block label despite no primary cells")
        if qual_summary is not None and not qual_summary["passed"]:
            problems.append(
                "artifact records qualification passed but the "
                "qualification parts do not pass")
        if qual_summary is not None:
            try:
                recomputed = evaluate_block(
                    qual_parts, {}, cycles=artifact_cycles)
                _compare_fields(
                    artifact, recomputed,
                    ("kind", "status", "prereg", "prereg_sha256", "grant",
                     "seeds", "qualification_seeds", "arms", "cycles",
                     "removal_cycle", "primary_cycle", "transfer_split",
                     "endpoint", "residual_state", "qualification",
                     "qualification_digest", "gates", "block_label",
                     "message"),
                    problems)
            except Exception as exc:
                problems.append("could not recompute block: %s" % exc)
    else:
        problems.append(
            "artifact status %r is not RUN, QUALIFICATION_PASSED or "
            "QUALIFICATION_FAILED" % status)

    if not PAGE.exists():
        problems.append("missing page %s" % PAGE)
    else:
        try:
            if PAGE.read_text(encoding="utf-8") != _render_page(artifact):
                problems.append("page does not match the rendered artifact")
        except Exception as exc:
            problems.append("could not render page for comparison: %s" % exc)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify", action="store_true",
                        help="run the five qualification cells (G0)")
    parser.add_argument("--measure", action="store_true",
                        help="run one primary seed and write its parts")
    parser.add_argument("--finish", action="store_true",
                        help="evaluate gates/contrast from parts and write "
                             "artifact + page")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--seed", type=int, default=REPLICATE_SEED)
    parser.add_argument("--cycles", type=int, default=FULL_CYCLES)
    parser.add_argument("--replicate", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.check:
        problems = check()
        if problems:
            print("causal-sufficiency subject-side V2 check: FAILED")
            for problem in problems:
                print(" - %s" % problem)
            return 1
        print("causal-sufficiency subject-side V2 check: ok")
        return 0

    if args.render:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        render_page(artifact)
        print("rendered %s" % PAGE)
        return 0

    grant_problem = _grant_problem()
    if grant_problem:
        print("BLOCKED: %s. The pre-registration requires a dated grant naming "
              "the pre-registration and its SHA-256 before any cell runs."
              % grant_problem, file=sys.stderr)
        return 2

    if args.cycles != FULL_CYCLES:
        print("BLOCKED: the V2 protocol fixes cycles at %d." % FULL_CYCLES,
              file=sys.stderr)
        return 2

    if args.qualify:
        results = []
        for index, seed in enumerate(QUALIFICATION_SEEDS):
            result = run_qualification_seed(seed, index, cycles=args.cycles)
            _write_qualification_part(result)
            results.append(result)
        passed = all(r["pass"] for r in results)
        print("qualification %s; wrote %d parts" % (
            "PASSED" if passed else "FAILED", len(results)))
        return 0

    if args.finish:
        try:
            qual_parts = _load_qualification_parts()
            primary_parts = _load_primary_parts()
            artifact = evaluate_block(
                qual_parts, primary_parts, cycles=args.cycles)
        except Exception as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 2
        artifact = _write_artifact(artifact)
        render_page(artifact)
        print("causal-sufficiency subject-side V2: %s" % (
            artifact.get("block_label") or artifact["status"]))
        return 0

    if args.measure:
        if args.seed not in PRIMARY_SEEDS:
            print("BLOCKED: seed %s is not a V2 primary seed."
                  % args.seed, file=sys.stderr)
            return 2
        if args.replicate and args.seed != REPLICATE_SEED:
            print("BLOCKED: the replicate seed is %s." % REPLICATE_SEED,
                  file=sys.stderr)
            return 2
        try:
            qual_parts = _load_qualification_parts()
            qual = evaluate_qualification(qual_parts, cycles=args.cycles)
        except Exception as exc:
            print("BLOCKED: qualification could not be evaluated: %s" % exc,
                  file=sys.stderr)
            return 2
        if qual["missing_seeds"]:
            print("BLOCKED: missing qualification parts for seeds %s; run "
                  "--qualify first." % qual["missing_seeds"], file=sys.stderr)
            return 2
        if not qual["passed"]:
            print("BLOCKED: G0 qualification failed; no primary cell may run.",
                  file=sys.stderr)
            return 2
        result = run_primary_seed(
            seed=args.seed, cycles=args.cycles, replicate=args.replicate)
        digest = _qualification_digest(qual)
        paths = [_write_primary_part(result, arm, digest) for arm in ARMS]
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("measured primary seed %s (replicate=%s); wrote %d parts" % (
                args.seed, args.replicate, len(paths)))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

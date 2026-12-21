"""Durable-removal regeneration experiment for Organica 0.18.0.

Pre-registration:
    docs/CAUSAL-SUFFICIENCY-REGENERATION-PREREGISTRATION-2026-12-21.md

The block tests one rule added in the versioned 0.18.0 build:
`MemoryService.remove_outgoing_temporal_edges(tag_from, durable)` deletes the
target's outgoing `precedes` rows and, when `durable=True`, records the
removed `(tag_from, tag_to)` pairs in `temporal_tombstones` so later
`_record_temporal_edges` calls skip those exact pairs.

Three arms share the same shipped build, seed, world, ingestion order and
evaluation split:

    no_removal        train 200 cycles; remove nothing at cycle 110
    removal_control   remove target outgoing rows with durable=False at 110
    durable_removal   remove target outgoing rows with durable=True at 110

The primary endpoint is the cycle-200 transfer-split log-loss difference
`durable_removal` minus `removal_control`, paired over five primary seeds.
It uses scratch databases only and changes no engine code.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
import uuid
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
HARNESS = Path(__file__).resolve()
sys.path.insert(0, str(REPO))

from organica.memory import MemoryService  # noqa: E402
from organica.sleep import SleepService  # noqa: E402
from benchmarks import engine_pin, engine_stamp  # noqa: E402
from benchmarks.acquisition_compositional import (  # noqa: E402
    PHASE_ACQUISITION,
    PHASE_TRANSFER,
    generate_compositional_world,
)
from benchmarks.functional_utility_transfer_experiment import (  # noqa: E402
    _base_rates,
    _evaluate,
    _indices,
    _make_scratch_db,
    _organica_prob,
    _tuned_bigram,
)

FULL_CYCLES = PHASE_TRANSFER[1]  # 200
REMOVAL_CYCLE = PHASE_ACQUISITION[1]  # 110
PRIMARY_CYCLE = FULL_CYCLES  # 200

PRIMARY_SEEDS = (20500101, 20500102, 20500103, 20500104, 20500105)
REPLICATE_SEED = 20500101
BOOTSTRAP_SEED = 20500106
BOOTSTRAP_REPLICATES = 10000
FLOOR_RESOLUTION = 1e-6

ARMS = ("no_removal", "removal_control", "durable_removal")
ENDPOINT = "late_transfer_split_log_loss_difference_cycle_200"
RESIDUAL_STATE = (
    "only the target tag's outgoing temporal rows are deleted; co-occurrence "
    "counts, tag-frequency counts and event rows remain; in durable_removal "
    "the tombstone table also holds the removed pair keys"
)

EXPECTED_ENGINE_VERSION = "0.18.0"
EXPECTED_MEMORY_CLASS = "organica.memory.MemoryService"
EXPECTED_SLEEP_CLASS = "organica.sleep.SleepService"
EXPECTED_RUNNER = "benchmarks.causal_sufficiency_regeneration"
# The pre-registration's G1 asks for the shipped build identity, not a
# runner label. The harness records its canonical module name explicitly so
# an invocation through `python -m` (where engine_stamp sees `__name__ ==
# "__main__"`) has the same provenance as an imported call. It also hashes
# its own bytes before any cell and records that digest in every part and in
# the artifact, so an edit after a cell is written fails the gate/check.

PREREG_DOC = (REPO / "docs" /
              "CAUSAL-SUFFICIENCY-REGENERATION-PREREGISTRATION-2026-12-21.md")
GRANT_DOC = (REPO / "docs" /
             "AUTHORISATION-CAUSAL-SUFFICIENCY-REGENERATION.md")
ARTIFACT = REPO / "docs" / "causal_sufficiency_regeneration.json"
PARTS_DIR = REPO / "docs" / "causal_sufficiency_regeneration" / "parts"
PAGE = REPO / "docs" / "CAUSAL-SUFFICIENCY-REGENERATION.md"

_COMMIT = re.compile(r"^[0-9a-f]{40}$")


# ---------------------------------------------------------------------------
# Grant and build identity
# ---------------------------------------------------------------------------

def _rel(path: Path) -> str:
    try:
        return path.relative_to(REPO).as_posix()
    except ValueError:
        return path.as_posix()


def _prereg_sha256() -> str:
    return hashlib.sha256(PREREG_DOC.read_bytes()).hexdigest()


def _harness_sha256() -> str:
    return hashlib.sha256(HARNESS.read_bytes()).hexdigest()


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


def _expected_engine_sha256() -> str:
    return engine_stamp.engine_sha256()


def _engine_build_problems() -> list[str]:
    problems: list[str] = []
    pin = engine_pin.load_pin()
    problems.extend(engine_pin.compare(pin))
    if pin.get("version") != EXPECTED_ENGINE_VERSION:
        problems.append(
            "engine pin version %r is not %s"
            % (pin.get("version"), EXPECTED_ENGINE_VERSION))
    if engine_stamp.engine_version() != EXPECTED_ENGINE_VERSION:
        problems.append(
            "package version %r is not %s"
            % (engine_stamp.engine_version(), EXPECTED_ENGINE_VERSION))
    return problems


# ---------------------------------------------------------------------------
# Organism helpers
# ---------------------------------------------------------------------------

def _outgoing_count(mem: MemoryService, tag: str) -> int:
    row = mem._conn.execute(
        "SELECT COUNT(*) FROM precedes WHERE tag_from = ?", (tag,)
    ).fetchone()
    return int(row[0])


def _tombstone_count(mem: MemoryService) -> int:
    row = mem._conn.execute(
        "SELECT COUNT(*) FROM temporal_tombstones").fetchone()
    return int(row[0])


def _train_range(world: dict, mem: MemoryService, sleep: SleepService,
                 start_cycle: int, end_cycle: int,
                 track_tag: str | None = None
                 ) -> tuple[Any, list[dict[str, int]]]:
    events = world["events"]
    trainable = world["trainable"]
    events_per_cycle = world["config"]["events_per_cycle"]
    counts: list[dict[str, int]] = []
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
        if track_tag is not None:
            counts.append({
                "sleep_cycle": cycle + 1,
                "count": _outgoing_count(mem, track_tag),
            })
    return last_report, counts


def _world_digest(world: dict) -> str:
    payload = {
        "events": world["events"],
        "config": world["config"],
        "held_cell": world["held_cell"],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _diff(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return round(a - b, 6)


# ---------------------------------------------------------------------------
# Primary cells
# ---------------------------------------------------------------------------

def _run_primary_arm(world: dict, cycles: int, arm: str, target: str,
                     vocab: list[str], base_rates: dict[str, float],
                     transfer_contexts: list[str],
                     transfer_observations: list[str],
                     baseline_transfer: dict[str, Any],
                     baseline_info: dict[str, Any]) -> dict[str, Any]:
    db_path = _make_scratch_db("causal_regen_%s" % arm)
    mem = MemoryService(str(db_path))
    sleep = SleepService(mem)

    _train_range(world, mem, sleep, 0, REMOVAL_CYCLE)
    before = _outgoing_count(mem, target)

    removed = 0
    durable: bool | None
    if arm == "no_removal":
        durable = None
    elif arm == "removal_control":
        durable = False
        removed = mem.remove_outgoing_temporal_edges(target, durable=False)
    elif arm == "durable_removal":
        durable = True
        removed = mem.remove_outgoing_temporal_edges(target, durable=True)
    else:
        mem.close()
        raise ValueError("unknown arm %r" % arm)

    post_removal = _outgoing_count(mem, target)
    tombstone_post = _tombstone_count(mem)

    cycle_110_prob = _organica_prob(mem, vocab, base_rates)
    cycle_110_organica = _evaluate(
        cycle_110_prob, transfer_contexts, transfer_observations, vocab)

    _, tracked_counts = _train_range(
        world, mem, sleep, REMOVAL_CYCLE, cycles, track_tag=target)

    cycle_200_prob = _organica_prob(mem, vocab, base_rates)
    cycle_200_organica = _evaluate(
        cycle_200_prob, transfer_contexts, transfer_observations, vocab)

    final_target = _outgoing_count(mem, target)
    tombstone_final = _tombstone_count(mem)
    obs_rows = mem._conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'observe' "
        "AND source = 'env'"
    ).fetchone()[0]
    total_rows = mem._conn.execute(
        "SELECT COUNT(*) FROM events").fetchone()[0]

    memory_class = type(mem).__module__ + "." + type(mem).__qualname__
    sleep_class = type(sleep).__module__ + "." + type(sleep).__qualname__
    mem.close()

    baseline_record = {
        "family": baseline_info.get("family"),
        "config": baseline_info.get("config"),
        "tuning_log_loss": baseline_info.get("tuning_log_loss"),
        "log_loss": baseline_transfer.get("log_loss"),
        "brier": baseline_transfer.get("brier"),
        "n": baseline_transfer.get("n"),
    }

    return {
        "ok": True,
        "database": str(db_path),
        "arm": arm,
        "remove_tag": None if arm == "no_removal" else target,
        "durable": durable,
        "edges_removed": int(removed),
        "edge_counts": {
            "before": int(before),
            "post_removal": int(post_removal),
            "final": int(final_target),
        },
        "target_outgoing_after_each_sleep_cycle": tracked_counts,
        "tombstone_rows": {
            "post_removal": int(tombstone_post),
            "final": int(tombstone_final),
        },
        "rows": {
            "observe_env": int(obs_rows),
            "events_total": int(total_rows),
        },
        "transfer_cycle_110": {
            "organica": cycle_110_organica,
            "baseline": baseline_record,
            "margin_baseline_minus_organica": _diff(
                baseline_transfer.get("log_loss"),
                cycle_110_organica.get("log_loss")),
        },
        "transfer_cycle_200": {
            "organica": cycle_200_organica,
            "baseline": baseline_record,
            "margin_baseline_minus_organica": _diff(
                baseline_transfer.get("log_loss"),
                cycle_200_organica.get("log_loss")),
        },
        "bigram_baseline_transfer": baseline_record,
        "memory_class": memory_class,
        "sleep_class": sleep_class,
        "primary_cycle": PRIMARY_CYCLE,
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
    }


def run_primary_seed(seed: int, cycles: int = FULL_CYCLES,
                     replicate: bool = False) -> dict[str, Any]:
    if seed not in PRIMARY_SEEDS:
        raise ValueError("seed %s is not a regeneration primary seed" % seed)
    if replicate and seed != REPLICATE_SEED:
        raise ValueError("the regeneration replicate seed is %s"
                         % REPLICATE_SEED)
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the regeneration protocol fixes cycles at %d, got %s"
            % (FULL_CYCLES, cycles))
    world = generate_compositional_world(seed=seed, cycles=cycles)
    target = sorted(world["held_cell_tags"])[0]
    vocab = sorted(set(
        tag for event in world["events"] for tag in event.split()))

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
    baseline_transfer = _evaluate(
        baseline_prob, transfer_contexts, transfer_observations, vocab)

    arms_result: dict[str, Any] = {}
    for arm in ARMS:
        arms_result[arm] = _run_primary_arm(
            world, cycles, arm, target, vocab, base_rates,
            transfer_contexts, transfer_observations,
            baseline_transfer, baseline_info)

    return {
        "ok": True,
        "seed": seed,
        "cycles": cycles,
        "replicate": bool(replicate),
        "target_tag": target,
        "target_cell": world["tag_to_cell"].get(target),
        "held_cell": world["held_cell"],
        "world_digest": _world_digest(world),
        "world_config": world["config"],
        "vocabulary_size": len(vocab),
        "baseline": baseline_info,
        "prereg_sha256": _prereg_sha256(),
        "process_id": os.getpid(),
        "run_id": uuid.uuid4().hex,
        "arms": arms_result,
        "primary_cycle": PRIMARY_CYCLE,
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
    }


def _primary_part_path(seed: int, arm: str, replicate: bool) -> Path:
    suffix = "__replicate" if replicate else ""
    return PARTS_DIR / f"seed_{seed}__{arm}{suffix}.json"


def _write_primary_part(seed_data: dict[str, Any], arm: str) -> Path:
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    part = {
        "kind": "causal_sufficiency_regeneration_primary_cell",
        "seed": seed_data["seed"],
        "arm": arm,
        "replicate": seed_data["replicate"],
        "cycles": seed_data["cycles"],
        "target_tag": seed_data["target_tag"],
        "target_cell": seed_data["target_cell"],
        "held_cell": seed_data["held_cell"],
        "world_digest": seed_data["world_digest"],
        "world_config": seed_data["world_config"],
        "prereg_sha256": seed_data["prereg_sha256"],
        "harness_sha256": _harness_sha256(),
        "process_id": seed_data["process_id"],
        "run_id": seed_data["run_id"],
        "arm_result": seed_data["arms"][arm],
        "runner": EXPECTED_RUNNER,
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
    if not PARTS_DIR.exists():
        return parts
    for path in sorted(PARTS_DIR.glob("seed_*__*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        key = (int(data["seed"]), str(data["arm"]), bool(data["replicate"]))
        parts[key] = data
    return parts


# ---------------------------------------------------------------------------
# Statistics, gates and artifact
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


def _contrast_class(lo: float, hi: float, floor: float) -> str:
    if lo > floor:
        return "PERSISTS"
    if hi < -floor:
        return "REVERSED"
    if lo >= -floor and hi <= floor:
        return "NO_DIFFERENCE"
    return "UNRESOLVED"


def _block_label(gates: dict[str, Any],
                 contrast_class: str | None) -> str:
    if not all(g["pass"] for g in gates.values()):
        return "VOID"
    if contrast_class is None:
        return "VOID"
    return {
        "PERSISTS": "RECREATION_REQUIRED",
        "REVERSED": "RECREATION_OPPOSED",
        "NO_DIFFERENCE": "RECREATION_NOT_REQUIRED",
        "UNRESOLVED": "INCONCLUSIVE",
    }[contrast_class]


def _part_problems(part: dict[str, Any], seed: int, arm: str,
                   replicate: bool, expected_sha: str,
                   expected_cycles: int) -> list[str]:
    label = "seed %s arm %s%s" % (
        seed, arm, " (replicate)" if replicate else "")
    problems: list[str] = []
    if part.get("kind") != "causal_sufficiency_regeneration_primary_cell":
        problems.append("part %s kind does not match" % label)
    if part.get("seed") != seed:
        problems.append("part %s seed does not match" % label)
    if part.get("arm") != arm:
        problems.append("part %s arm does not match" % label)
    if bool(part.get("replicate")) != replicate:
        problems.append("part %s replicate flag does not match" % label)
    if part.get("cycles") != expected_cycles:
        problems.append("part %s cycles do not match the artifact" % label)
    if part.get("prereg_sha256") != expected_sha:
        problems.append(
            "part %s prereg_sha256 does not match the pre-registration"
            % label)
    if part.get("harness_sha256") != _harness_sha256():
        problems.append(
            "part %s harness_sha256 does not match the frozen harness"
            % label)
    for field in ("target_tag", "target_cell", "held_cell", "world_digest",
                  "world_config", "process_id", "run_id"):
        if part.get(field) in (None, ""):
            problems.append("part %s is missing %s" % (label, field))
    if not isinstance(part.get("arm_result"), dict):
        problems.append("part %s arm_result is not a JSON object" % label)
    return problems


def _part_build_problems(part: dict[str, Any], label: str,
                         expected_sha: str) -> list[str]:
    problems: list[str] = []
    if part.get("engine_version") != EXPECTED_ENGINE_VERSION:
        problems.append(
            "%s engine_version %r is not %s"
            % (label, part.get("engine_version"), EXPECTED_ENGINE_VERSION))
    if part.get("engine_sha256") != expected_sha:
        problems.append(
            "%s engine_sha256 does not match docs/engine_pin.json" % label)
    if part.get("runner") != EXPECTED_RUNNER:
        problems.append(
            "%s runner %r is not %s"
            % (label, part.get("runner"), EXPECTED_RUNNER))
    commit = part.get("engine_commit")
    if not isinstance(commit, str) or not _COMMIT.match(commit):
        problems.append("%s engine_commit is not a 40-character sha" % label)
    result = part.get("arm_result") or {}
    if result.get("memory_class") != EXPECTED_MEMORY_CLASS:
        problems.append("%s memory class is not the shipped build" % label)
    if result.get("sleep_class") != EXPECTED_SLEEP_CLASS:
        problems.append("%s sleep class is not the shipped build" % label)
    return problems


def _require_part(parts: dict[tuple[int, str, bool], dict[str, Any]],
                  seed: int, arm: str, replicate: bool,
                  expected_sha: str, cycles: int) -> dict[str, Any]:
    key = (seed, arm, replicate)
    if key not in parts:
        raise ValueError("missing primary part %s" % (key,))
    part = parts[key]
    problems = _part_problems(part, seed, arm, replicate,
                              expected_sha, cycles)
    if problems:
        raise ValueError("; ".join(problems))
    return part


def _gate_detail_common(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "seed": row["seed"],
        "target_tag": row["target_tag"],
        "target_cell": row["target_cell"],
    }


def evaluate_block(primary_parts: dict[tuple[int, str, bool], dict[str, Any]],
                   cycles: int = FULL_CYCLES) -> dict[str, Any]:
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the regeneration protocol fixes cycles at %d, got %r"
            % (FULL_CYCLES, cycles))
    expected_sha = _prereg_sha256()
    allowed = {
        (seed, arm, False) for seed in PRIMARY_SEEDS for arm in ARMS
    } | {
        (REPLICATE_SEED, arm, True) for arm in ARMS
    }
    unexpected = sorted(key for key in primary_parts if key not in allowed)
    if unexpected:
        raise ValueError("unexpected primary parts %s" % unexpected)

    parts_by_seed: dict[int, dict[str, dict[str, Any]]] = {}
    for seed in PRIMARY_SEEDS:
        parts_by_seed[seed] = {
            arm: _require_part(primary_parts, seed, arm, False,
                               expected_sha, cycles)
            for arm in ARMS
        }
    replicate_parts = {
        arm: _require_part(primary_parts, REPLICATE_SEED, arm, True,
                           expected_sha, cycles)
        for arm in ARMS
    }

    # ---- G6 floor first: G4 needs the floor ----
    rep_pairs: list[dict[str, Any]] = []
    rep_diffs: list[float] = []
    rep_values_ok = True
    for arm in ARMS:
        pri = parts_by_seed[REPLICATE_SEED][arm]["arm_result"]
        rep = replicate_parts[arm]["arm_result"]
        for cycle_key in ("transfer_cycle_110", "transfer_cycle_200"):
            pri_ll = pri[cycle_key]["organica"].get("log_loss")
            rep_ll = rep[cycle_key]["organica"].get("log_loss")
            diff = (abs(rep_ll - pri_ll)
                    if (rep_ll is not None and pri_ll is not None) else None)
            if diff is None:
                rep_values_ok = False
            else:
                rep_diffs.append(diff)
            rep_pairs.append({
                "kind": "%s_%s" % (arm, cycle_key),
                "primary": pri_ll,
                "replicate": rep_ll,
                "abs_diff": round(diff, 12) if diff is not None else None,
            })

    pri_control = parts_by_seed[REPLICATE_SEED]["removal_control"][
        "arm_result"]["transfer_cycle_200"]["organica"].get("log_loss")
    pri_durable = parts_by_seed[REPLICATE_SEED]["durable_removal"][
        "arm_result"]["transfer_cycle_200"]["organica"].get("log_loss")
    rep_control = replicate_parts["removal_control"][
        "arm_result"]["transfer_cycle_200"]["organica"].get("log_loss")
    rep_durable = replicate_parts["durable_removal"][
        "arm_result"]["transfer_cycle_200"]["organica"].get("log_loss")
    pri_contrast = _diff(pri_durable, pri_control)
    rep_contrast = _diff(rep_durable, rep_control)
    derived_diff = (abs(rep_contrast - pri_contrast)
                    if (rep_contrast is not None
                        and pri_contrast is not None) else None)
    if derived_diff is None:
        rep_values_ok = False
    else:
        rep_diffs.append(derived_diff)
    rep_pairs.append({
        "kind": "derived_primary_contrast_cycle_200",
        "primary": pri_contrast,
        "replicate": rep_contrast,
        "abs_diff": round(derived_diff, 12)
        if derived_diff is not None else None,
    })

    primary_pids = {
        parts_by_seed[REPLICATE_SEED][arm].get("process_id")
        for arm in ARMS
    }
    replicate_pids = {
        replicate_parts[arm].get("process_id") for arm in ARMS
    }
    second_process = (
        None not in primary_pids
        and None not in replicate_pids
        and len(primary_pids) == 1
        and len(replicate_pids) == 1
        and primary_pids != replicate_pids
    )
    max_diff = max(rep_diffs) if rep_diffs else 0.0
    floor = max(FLOOR_RESOLUTION, max_diff)
    g6_pass = bool(
        rep_values_ok and len(rep_diffs) == 7 and second_process)

    # ---- Seed rows ----
    seed_rows: list[dict[str, Any]] = []
    for seed in PRIMARY_SEEDS:
        arms = parts_by_seed[seed]
        ll_no_110 = arms["no_removal"]["arm_result"][
            "transfer_cycle_110"]["organica"].get("log_loss")
        ll_control_110 = arms["removal_control"]["arm_result"][
            "transfer_cycle_110"]["organica"].get("log_loss")
        ll_durable_110 = arms["durable_removal"]["arm_result"][
            "transfer_cycle_110"]["organica"].get("log_loss")
        ll_no_200 = arms["no_removal"]["arm_result"][
            "transfer_cycle_200"]["organica"].get("log_loss")
        ll_control_200 = arms["removal_control"]["arm_result"][
            "transfer_cycle_200"]["organica"].get("log_loss")
        ll_durable_200 = arms["durable_removal"]["arm_result"][
            "transfer_cycle_200"]["organica"].get("log_loss")

        early_control = _diff(ll_control_110, ll_no_110)
        early_durable = _diff(ll_durable_110, ll_no_110)
        late_control = _diff(ll_control_200, ll_no_200)
        late_durable = _diff(ll_durable_200, ll_no_200)
        primary_difference = _diff(ll_durable_200, ll_control_200)

        meta = arms["removal_control"]
        seed_rows.append({
            "seed": seed,
            "target_tag": meta["target_tag"],
            "target_cell": meta["target_cell"],
            "held_cell": meta["held_cell"],
            "world_digest": meta["world_digest"],
            "log_loss": {
                "no_removal": {"cycle_110": ll_no_110,
                               "cycle_200": ll_no_200},
                "removal_control": {"cycle_110": ll_control_110,
                                    "cycle_200": ll_control_200},
                "durable_removal": {"cycle_110": ll_durable_110,
                                    "cycle_200": ll_durable_200},
            },
            "early_causal_delta": {
                "removal_control": early_control,
                "durable_removal": early_durable,
            },
            "late_causal_delta": {
                "removal_control": late_control,
                "durable_removal": late_durable,
            },
            "primary_difference": primary_difference,
            "edges_removed": {
                "removal_control": arms["removal_control"][
                    "arm_result"]["edges_removed"],
                "durable_removal": arms["durable_removal"][
                    "arm_result"]["edges_removed"],
            },
            "target_outgoing": {
                arm: {
                    "before": arms[arm]["arm_result"]["edge_counts"]["before"],
                    "final": arms[arm]["arm_result"]["edge_counts"]["final"],
                }
                for arm in ARMS
            },
            "tombstone_rows": {
                arm: arms[arm]["arm_result"]["tombstone_rows"]
                for arm in ARMS
            },
            "arms": {arm: arms[arm]["arm_result"] for arm in ARMS},
        })

    # ---- G1 shipped_build_identity ----
    build_problems = _engine_build_problems()
    part_build_problems: list[str] = []
    for part in list(primary_parts.values()):
        label = "seed %s arm %s%s" % (
            part.get("seed"), part.get("arm"),
            " (replicate)" if part.get("replicate") else "")
        part_build_problems.extend(
            _part_build_problems(part, label, _expected_engine_sha256()))
    g1_pass = bool(not build_problems and not part_build_problems)

    # ---- G2 removal_fired ----
    g2_details = []
    for row in seed_rows:
        results = row["arms"]
        no = results["no_removal"]
        ctrl = results["removal_control"]
        dur = results["durable_removal"]
        ok = (
            no["edge_counts"]["before"] >= 1
            and ctrl["edge_counts"]["before"] >= 1
            and dur["edge_counts"]["before"] >= 1
            and no["edge_counts"]["post_removal"]
            == no["edge_counts"]["before"]
            and ctrl["edge_counts"]["post_removal"] == 0
            and dur["edge_counts"]["post_removal"] == 0
            and ctrl["edges_removed"] == ctrl["edge_counts"]["before"]
            and dur["edges_removed"] == dur["edge_counts"]["before"]
        )
        g2_details.append({
            **_gate_detail_common(row),
            "pass": bool(ok),
            "no_removal_before": no["edge_counts"]["before"],
            "no_removal_post": no["edge_counts"]["post_removal"],
            "removal_control_before": ctrl["edge_counts"]["before"],
            "removal_control_post": ctrl["edge_counts"]["post_removal"],
            "removal_control_edges_removed": ctrl["edges_removed"],
            "durable_removal_before": dur["edge_counts"]["before"],
            "durable_removal_post": dur["edge_counts"]["post_removal"],
            "durable_removal_edges_removed": dur["edges_removed"],
        })
    g2_pass = all(d["pass"] for d in g2_details)

    # ---- G3 same_build_single_variable ----
    g3_details = []
    for row in seed_rows:
        parts = parts_by_seed[row["seed"]]
        observe_counts = {
            arm: row["arms"][arm]["rows"]["observe_env"] for arm in ARMS
        }
        same_counts = (
            len(set(observe_counts.values())) == 1
            and all(isinstance(value, int)
                    and not isinstance(value, bool) and value > 0
                    for value in observe_counts.values())
        )
        metadata_same = all(
            parts[arm].get(field) == parts["removal_control"].get(field)
            for arm in ARMS
            for field in ("world_digest", "world_config", "target_tag",
                          "target_cell", "held_cell")
        )
        ctrl_110 = row["arms"]["removal_control"][
            "transfer_cycle_110"]["organica"].get("log_loss")
        dur_110 = row["arms"]["durable_removal"][
            "transfer_cycle_110"]["organica"].get("log_loss")
        same_early = (
            ctrl_110 is not None and dur_110 is not None
            and ctrl_110 == dur_110
        )
        g3_details.append({
            **_gate_detail_common(row),
            "pass": bool(same_counts and metadata_same and same_early),
            "observe_env": observe_counts,
            "same_world_metadata": bool(metadata_same),
            "cycle_110_control": ctrl_110,
            "cycle_110_durable": dur_110,
            "cycle_110_abs_diff": (
                round(abs(ctrl_110 - dur_110), 12)
                if (ctrl_110 is not None and dur_110 is not None)
                else None),
        })
    g3_pass = all(d["pass"] for d in g3_details)

    # ---- G4 initial_effect_present ----
    early_deltas = [row["early_causal_delta"]["removal_control"]
                    for row in seed_rows]
    early_complete = all(value is not None for value in early_deltas)
    early_mean_unrounded = (
        sum(early_deltas) / len(early_deltas)
        if early_complete and early_deltas else None)
    early_positive = sum(1 for value in early_deltas
                         if value is not None and value > 0)
    g4_pass = bool(
        early_mean_unrounded is not None
        and early_mean_unrounded > floor
        and early_positive >= 4)

    # ---- G5 tombstone_live ----
    g5_details = []
    for row in seed_rows:
        results = row["arms"]
        dur = results["durable_removal"]
        ctrl = results["removal_control"]
        tracked = dur["target_outgoing_after_each_sleep_cycle"]
        cycles_ok = (
            isinstance(tracked, list)
            and len(tracked) == FULL_CYCLES - REMOVAL_CYCLE
            and [item.get("sleep_cycle") for item in tracked]
            == list(range(REMOVAL_CYCLE + 1, FULL_CYCLES + 1))
        )
        zero_all = bool(
            cycles_ok and all(item.get("count") == 0 for item in tracked))
        durable_final_zero = dur["edge_counts"]["final"] == 0
        tombstones_match = (
            dur["tombstone_rows"]["post_removal"] == dur["edges_removed"]
            and dur["tombstone_rows"]["final"] == dur["edges_removed"]
        )
        control_final_regenerated = ctrl["edge_counts"]["final"] >= 1
        g5_details.append({
            **_gate_detail_common(row),
            "pass": bool(zero_all and durable_final_zero
                         and tombstones_match
                         and control_final_regenerated),
            "durable_tracked_cycles": len(tracked) if isinstance(
                tracked, list) else None,
            "durable_all_zero_111_200": zero_all,
            "durable_final": dur["edge_counts"]["final"],
            "durable_tombstone_rows": dur["tombstone_rows"],
            "durable_edges_removed": dur["edges_removed"],
            "removal_control_final": ctrl["edge_counts"]["final"],
        })
    g5_pass = all(d["pass"] for d in g5_details)

    # ---- G7 endpoint_is_the_claim ----
    endpoint_ok = (
        all(
            row["log_loss"][arm][cycle] is not None
            for row in seed_rows for arm in ARMS
            for cycle in ("cycle_110", "cycle_200")
        )
        and all(
            row["primary_difference"] is not None for row in seed_rows
        )
        and all(
            row["arms"][arm].get("endpoint") == ENDPOINT
            and row["arms"][arm].get("primary_cycle") == PRIMARY_CYCLE
            for row in seed_rows for arm in ARMS
        )
    )
    g7_pass = bool(endpoint_ok)

    # ---- G8 seed_axis_live ----
    digests = [row["world_digest"] for row in seed_rows]
    no_removal_late = [row["log_loss"]["no_removal"]["cycle_200"]
                       for row in seed_rows]
    control_early = [row["early_causal_delta"]["removal_control"]
                     for row in seed_rows]
    complete_axis = (
        all(value is not None for value in no_removal_late)
        and all(value is not None for value in control_early)
        and all(digests)
    )
    distinct_digests = len(set(digests))
    distinct_late = (len(set(no_removal_late))
                     if complete_axis else 0)
    distinct_early = (len(set(control_early))
                      if complete_axis else 0)
    g8_pass = bool(
        complete_axis and len(seed_rows) == len(PRIMARY_SEEDS)
        and distinct_digests >= 2 and distinct_late >= 2
        and distinct_early >= 2)

    gates = {
        "G1_shipped_build_identity": {
            "pass": g1_pass,
            "build_problems": build_problems,
            "part_build_problems": part_build_problems,
            "expected_engine_version": EXPECTED_ENGINE_VERSION,
            "expected_engine_sha256": _expected_engine_sha256(),
        },
        "G2_removal_fired": {
            "pass": g2_pass, "details": g2_details,
        },
        "G3_same_build_single_variable": {
            "pass": g3_pass, "details": g3_details,
        },
        "G4_initial_effect_present": {
            "pass": g4_pass,
            "floor": round(floor, 12),
            "mean_cycle_110_control_causal_delta": (
                round(early_mean_unrounded, 6)
                if early_mean_unrounded is not None else None),
            "positive_seeds": int(early_positive),
            "total_seeds": len(early_deltas),
            "per_seed_cycle_110_control_causal_delta": early_deltas,
        },
        "G5_tombstone_live": {
            "pass": g5_pass, "details": g5_details,
        },
        "G6_floor_measurable": {
            "pass": g6_pass,
            "replicate_seed": REPLICATE_SEED,
            "second_process": bool(second_process),
            "primary_process_ids": sorted(str(pid)
                                          for pid in primary_pids),
            "replicate_process_ids": sorted(str(pid)
                                            for pid in replicate_pids),
            "pairs": rep_pairs,
            "largest_abs_replicate_diff": round(max_diff, 12),
            "floor_resolution": FLOOR_RESOLUTION,
            "floor": round(floor, 12),
        },
        "G7_endpoint_is_the_claim": {
            "pass": g7_pass,
            "endpoint": ENDPOINT,
            "primary_cycle": PRIMARY_CYCLE,
            "basis": "transfer_split_log_loss_only",
        },
        "G8_seed_axis_live": {
            "pass": g8_pass,
            "primary_seeds": list(PRIMARY_SEEDS),
            "distinct_world_digests": distinct_digests,
            "distinct_no_removal_cycle_200_log_losses": distinct_late,
            "distinct_removal_control_cycle_110_causal_deltas":
                distinct_early,
        },
    }

    all_gates_pass = all(gate["pass"] for gate in gates.values())
    contrast_values = [row["primary_difference"] for row in seed_rows]
    if all(value is not None for value in contrast_values):
        contrast_p = _bootstrap_ci(contrast_values)
    else:
        contrast_p = {
            "values": contrast_values,
            "mean": None,
            "lo": None,
            "hi": None,
            "n_values": 0,
            "replicates": BOOTSTRAP_REPLICATES,
            "seed": BOOTSTRAP_SEED,
        }
    contrast_p["values"] = contrast_values
    if all_gates_pass and contrast_p.get("lo") is not None:
        contrast_class = _contrast_class(
            contrast_p["lo"], contrast_p["hi"], floor)
    else:
        contrast_class = None
    block_label = _block_label(gates, contrast_class)

    return {
        "kind": "causal_sufficiency_regeneration",
        "status": "RUN",
        "prereg": _rel(PREREG_DOC),
        "prereg_sha256": expected_sha,
        "harness": _rel(HARNESS),
        "harness_sha256": _harness_sha256(),
        "grant": _rel(GRANT_DOC),
        "seeds": list(PRIMARY_SEEDS),
        "replicate_seed": REPLICATE_SEED,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "arms": list(ARMS),
        "cycles": cycles,
        "removal_cycle": REMOVAL_CYCLE,
        "primary_cycle": PRIMARY_CYCLE,
        "transfer_split": list(PHASE_TRANSFER),
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
        "seed_rows": seed_rows,
        "gates": gates,
        "contrast_p": contrast_p,
        "contrast_class": contrast_class,
        "floor": round(floor, 12),
        "block_label": block_label,
        "reading_rules": {
            "RECREATION_REQUIRED": (
                "lo > f: durable removal keeps cycle-200 prediction worse "
                "than same-build removal beyond the floor while target "
                "outgoing rows stay zero; supports store-time re-creation "
                "as necessary for regeneration in this engine/world/build."),
            "RECREATION_OPPOSED": (
                "hi < -f: durable removal makes cycle-200 prediction better "
                "than same-build removal beyond the floor; H1 is not "
                "supported and the sign needs a new pre-registration."),
            "RECREATION_NOT_REQUIRED": (
                "lo >= -f and hi <= f: the cycle-200 contrast is within the "
                "floor while the tombstone is live; the simple store-time "
                "re-creation account is refuted."),
            "INCONCLUSIVE": (
                "interval overlaps both the floor and effect region; no "
                "decision, remedy is a new pre-registration."),
            "VOID": (
                "a gate failed; no primary contrast or label is read from "
                "the block."),
        },
    }


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def _render_page(artifact: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Durable Removal of Temporal Edges — Results")
    lines.append("")
    lines.append("**Status:** %s. **Block label:** `%s`." % (
        artifact["status"], artifact["block_label"]))
    lines.append("")
    lines.append("Pre-registration: `%s` (SHA-256 `%s`)." % (
        artifact["prereg"], artifact["prereg_sha256"]))
    lines.append("Harness: `%s` (SHA-256 `%s`)." % (
        artifact.get("harness"), artifact.get("harness_sha256")))
    lines.append("Grant: `%s`." % artifact["grant"])
    lines.append("Engine: `%s` (`%s`, sha256 `%s`)." % (
        artifact.get("engine_version"), artifact.get("engine_commit"),
        artifact.get("engine_sha256")))
    lines.append("")
    lines.append("## Design")
    lines.append("")
    lines.append("- Primary seeds: %s." % ", ".join(
        "`%s`" % seed for seed in artifact["seeds"]))
    lines.append("- Replicate seed: `%s` (second process)." % (
        artifact["replicate_seed"]))
    lines.append("- Arms: %s; %s cycles each; removal at the cycle-%s "
                 "boundary." % (
                     ", ".join(artifact["arms"]), artifact["cycles"],
                     artifact["removal_cycle"]))
    lines.append("- Evaluation split: transfer split, cycles %s–%s; primary "
                 "endpoint: `%s` at cycle %s." % (
                     artifact["transfer_split"][0],
                     artifact["transfer_split"][1] - 1,
                     artifact["endpoint"], artifact["primary_cycle"]))
    lines.append("- Residual state: %s." % artifact["residual_state"])
    lines.append("")
    lines.append("## Gates")
    lines.append("")
    lines.append("| gate | pass | evidence |")
    lines.append("|---|---|---|")
    gates = artifact["gates"]
    g1 = gates["G1_shipped_build_identity"]
    lines.append("| G1 shipped_build_identity | %s | build problems=%s; part problems=%s |" % (
        "PASS" if g1["pass"] else "FAIL",
        len(g1["build_problems"]), len(g1["part_build_problems"])))
    g2 = gates["G2_removal_fired"]
    lines.append("| G2 removal_fired | %s | %s |" % (
        "PASS" if g2["pass"] else "FAIL",
        "; ".join(
            "seed %s: before=%s/%s/%s post=%s/%s/%s" % (
                d["seed"], d["no_removal_before"],
                d["removal_control_before"], d["durable_removal_before"],
                d["no_removal_post"], d["removal_control_post"],
                d["durable_removal_post"])
            for d in g2["details"])))
    g3 = gates["G3_same_build_single_variable"]
    lines.append("| G3 same_build_single_variable | %s | %s |" % (
        "PASS" if g3["pass"] else "FAIL",
        "; ".join(
            "seed %s: rows=%s metadata=%s c110 diff=%s" % (
                d["seed"],
                "/".join(str(d["observe_env"][arm]) for arm in ARMS),
                d["same_world_metadata"], d["cycle_110_abs_diff"])
            for d in g3["details"])))
    g4 = gates["G4_initial_effect_present"]
    lines.append("| G4 initial_effect_present | %s | mean cycle-110 control delta=%s; positive=%s/%s; floor=%s |" % (
        "PASS" if g4["pass"] else "FAIL",
        g4["mean_cycle_110_control_causal_delta"],
        g4["positive_seeds"], g4["total_seeds"], g4["floor"]))
    g5 = gates["G5_tombstone_live"]
    lines.append("| G5 tombstone_live | %s | %s |" % (
        "PASS" if g5["pass"] else "FAIL",
        "; ".join(
            "seed %s: durable all zero=%s tombstone post/final=%s/%s control final=%s" % (
                d["seed"], d["durable_all_zero_111_200"],
                d["durable_tombstone_rows"]["post_removal"],
                d["durable_tombstone_rows"]["final"],
                d["removal_control_final"])
            for d in g5["details"])))
    g6 = gates["G6_floor_measurable"]
    lines.append("| G6 floor_measurable | %s | second process=%s; largest diff=%s; floor=%s |" % (
        "PASS" if g6["pass"] else "FAIL", g6["second_process"],
        g6["largest_abs_replicate_diff"], g6["floor"]))
    g7 = gates["G7_endpoint_is_the_claim"]
    lines.append("| G7 endpoint_is_the_claim | %s | endpoint=%s at cycle %s (%s) |" % (
        "PASS" if g7["pass"] else "FAIL", g7["endpoint"],
        g7["primary_cycle"], g7["basis"]))
    g8 = gates["G8_seed_axis_live"]
    lines.append("| G8 seed_axis_live | %s | distinct digests=%s; distinct no_removal c200=%s; distinct control c110 deltas=%s |" % (
        "PASS" if g8["pass"] else "FAIL",
        g8["distinct_world_digests"],
        g8["distinct_no_removal_cycle_200_log_losses"],
        g8["distinct_removal_control_cycle_110_causal_deltas"]))
    lines.append("")
    lines.append("## Per-seed results")
    lines.append("")
    lines.append("| seed | target | LL no_removal c110/c200 | LL control c110/c200 | LL durable c110/c200 | early control delta | late control delta | P_s (durable - control c200) | control/durable final target rows | durable tombstone rows |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for row in artifact["seed_rows"]:
        ll = row["log_loss"]
        lines.append("| %s | %s | %s / %s | %s / %s | %s / %s | %s | %s | %s | %s / %s | %s |" % (
            row["seed"], row["target_tag"],
            ll["no_removal"]["cycle_110"],
            ll["no_removal"]["cycle_200"],
            ll["removal_control"]["cycle_110"],
            ll["removal_control"]["cycle_200"],
            ll["durable_removal"]["cycle_110"],
            ll["durable_removal"]["cycle_200"],
            row["early_causal_delta"]["removal_control"],
            row["late_causal_delta"]["removal_control"],
            row["primary_difference"],
            row["arms"]["removal_control"]["edge_counts"]["final"],
            row["arms"]["durable_removal"]["edge_counts"]["final"],
            row["arms"]["durable_removal"]["tombstone_rows"]["final"]))
    lines.append("")
    lines.append("## Primary contrast")
    lines.append("")
    cp = artifact["contrast_p"]
    lines.append("- P_s values: %s." % cp["values"])
    lines.append("- Mean: %s; 95%% percentile bootstrap [%s, %s] "
                 "(%s replicates, seed %s)." % (
                     cp["mean"], cp["lo"], cp["hi"],
                     cp["replicates"], cp["seed"]))
    lines.append("- Floor f: %s." % artifact["floor"])
    if artifact["block_label"] == "VOID":
        lines.append("- Contrast class: not read (VOID).")
    else:
        lines.append("- Contrast class: `%s`." % artifact["contrast_class"])
    lines.append("- Block label: `%s`." % artifact["block_label"])
    lines.append("")
    lines.append("## Readings fixed before any cell")
    lines.append("")
    for label in ("RECREATION_REQUIRED", "RECREATION_OPPOSED",
                  "RECREATION_NOT_REQUIRED", "INCONCLUSIVE", "VOID"):
        lines.append("- **`%s`** — %s" % (
            label, artifact["reading_rules"][label]))
    lines.append("")
    lines.append("## Limits")
    lines.append("")
    lines.append("No capability, transfer, retention or general engine claim "
                 "follows from any label. The block measures one world "
                 "family, one engine build, five primary seeds and one "
                 "removal point. Structural counts are used only in the "
                 "gates and are never the primary endpoint.")
    lines.append("")
    return "\n".join(lines) + "\n"


def render_page(artifact: dict[str, Any]) -> None:
    PAGE.write_text(_render_page(artifact), encoding="utf-8")


def _write_artifact(artifact: dict[str, Any]) -> dict[str, Any]:
    record = dict(artifact)
    record["runner"] = EXPECTED_RUNNER
    record = engine_stamp.stamp(record)
    ARTIFACT.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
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


# ---------------------------------------------------------------------------
# Check
# ---------------------------------------------------------------------------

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

    # Artifact build stamp.
    expected_build_sha = _expected_engine_sha256()
    if artifact.get("engine_version") != EXPECTED_ENGINE_VERSION:
        problems.append(
            "artifact engine_version %r is not %s"
            % (artifact.get("engine_version"), EXPECTED_ENGINE_VERSION))
    if artifact.get("engine_sha256") != expected_build_sha:
        problems.append(
            "artifact engine_sha256 does not match docs/engine_pin.json")
    if artifact.get("runner") != EXPECTED_RUNNER:
        problems.append(
            "artifact runner %r is not %s"
            % (artifact.get("runner"), EXPECTED_RUNNER))
    if artifact.get("harness_sha256") != _harness_sha256():
        problems.append(
            "artifact harness_sha256 does not match the frozen harness")
    commit = artifact.get("engine_commit")
    if not isinstance(commit, str) or not _COMMIT.match(commit):
        problems.append("artifact engine_commit is not a 40-character sha")

    try:
        primary_parts = _load_primary_parts()
    except Exception as exc:
        problems.append("could not load primary parts: %s" % exc)
        primary_parts = {}

    allowed = {
        (seed, arm, False) for seed in PRIMARY_SEEDS for arm in ARMS
    } | {
        (REPLICATE_SEED, arm, True) for arm in ARMS
    }
    for key in sorted(set(primary_parts) - allowed):
        problems.append("unexpected primary part %s" % (key,))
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
                    "part seed %s arm %s is not a JSON object" % (seed, arm))
                continue
            problems.extend(_part_problems(
                part, seed, arm, False, expected_sha, artifact_cycles))
            problems.extend(_part_build_problems(
                part, "seed %s arm %s" % (seed, arm), expected_build_sha))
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
        problems.extend(_part_problems(
            part, REPLICATE_SEED, arm, True, expected_sha, artifact_cycles))
        problems.extend(_part_build_problems(
            part, "seed %s arm %s (replicate)" % (REPLICATE_SEED, arm),
            expected_build_sha))

    if artifact.get("status") != "RUN":
        problems.append("artifact status %r is not RUN"
                        % artifact.get("status"))
    else:
        try:
            recomputed = evaluate_block(
                primary_parts, cycles=artifact_cycles)
            _compare_fields(
                artifact, recomputed,
                ("kind", "status", "prereg", "prereg_sha256",
                 "harness", "harness_sha256", "grant",
                 "seeds", "replicate_seed", "bootstrap_seed",
                 "bootstrap_replicates", "arms", "cycles",
                 "removal_cycle", "primary_cycle", "transfer_split",
                 "endpoint", "residual_state", "seed_rows", "gates",
                 "contrast_p", "contrast_class", "floor", "block_label",
                 "reading_rules"),
                problems)
        except Exception as exc:
            problems.append("could not recompute block: %s" % exc)

    if not PAGE.exists():
        problems.append("missing page %s" % PAGE)
    else:
        try:
            if PAGE.read_text(encoding="utf-8") != _render_page(artifact):
                problems.append(
                    "page does not match the rendered artifact")
        except Exception as exc:
            problems.append(
                "could not render page for comparison: %s" % exc)
    return problems


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true",
                        help="run one primary seed and write its three parts")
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
            print("causal-sufficiency regeneration check: FAILED")
            for problem in problems:
                print(" - %s" % problem)
            return 1
        print("causal-sufficiency regeneration check: ok")
        return 0

    if args.render:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        render_page(artifact)
        print("rendered %s" % PAGE)
        return 0

    grant_problem = _grant_problem()
    if grant_problem:
        print("BLOCKED: %s. The pre-registration requires a dated grant "
              "naming the pre-registration and its SHA-256 before any cell "
              "runs." % grant_problem, file=sys.stderr)
        return 2

    build_problems = _engine_build_problems()
    if build_problems:
        print("BLOCKED: engine build is not the pinned %s build: %s"
              % (EXPECTED_ENGINE_VERSION, "; ".join(build_problems)),
              file=sys.stderr)
        return 2

    if args.cycles != FULL_CYCLES:
        print("BLOCKED: the regeneration protocol fixes cycles at %d."
              % FULL_CYCLES, file=sys.stderr)
        return 2

    if args.finish:
        try:
            primary_parts = _load_primary_parts()
            artifact = evaluate_block(primary_parts, cycles=args.cycles)
        except Exception as exc:
            print("ERROR: %s" % exc, file=sys.stderr)
            return 2
        artifact = _write_artifact(artifact)
        render_page(artifact)
        print("causal-sufficiency regeneration: %s"
              % artifact.get("block_label"))
        return 0

    if args.measure:
        if args.seed not in PRIMARY_SEEDS:
            print("BLOCKED: seed %s is not a regeneration primary seed."
                  % args.seed, file=sys.stderr)
            return 2
        if args.replicate and args.seed != REPLICATE_SEED:
            print("BLOCKED: the replicate seed is %s." % REPLICATE_SEED,
                  file=sys.stderr)
            return 2
        result = run_primary_seed(
            seed=args.seed, cycles=args.cycles, replicate=args.replicate)
        paths = [_write_primary_part(result, arm) for arm in ARMS]
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("measured seed %s (replicate=%s, pid=%s); wrote %d parts"
                  % (args.seed, args.replicate, result["process_id"],
                     len(paths)))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

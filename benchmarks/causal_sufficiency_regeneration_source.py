"""Regeneration-source masking experiment for Organica 0.18.0.

Pre-registration:
    docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE-PREREGISTRATION-2026-12-21.md

The block tests whether store-time re-creation of removed temporal edges
needs new presentations of the held-cell to flip-P transitions during
cycles 110-199.  Four arms share the same shipped 0.18.0 build, seed, world,
pre-continuation history, removal boundary and transfer split:

    no_removal_normal   remove nothing; ingest normal continuation
    removal_normal      remove target outgoing rows at 110; normal continuation
    no_removal_masked   remove nothing; skip held-cell to flip-P events at 110-199
    removal_masked      remove target outgoing rows at 110; skip those events

The primary endpoint is the cycle-200 transfer-split log-loss difference in
differences:

    P_s = D_masked(s) - D_normal(s)
    D_arm(s) = LL_removal_arm(s, 200) - LL_no_removal_arm(s, 200)

The block uses scratch databases only and changes no engine code.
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

PRIMARY_SEEDS = (20510001, 20510002, 20510003, 20510004, 20510005)
REPLICATE_SEED = 20510001
BOOTSTRAP_SEED = 20510006
BOOTSTRAP_REPLICATES = 10000
FLOOR_RESOLUTION = 1e-6

ARMS = (
    "no_removal_normal",
    "removal_normal",
    "no_removal_masked",
    "removal_masked",
)
NO_REMOVAL_ARMS = ("no_removal_normal", "no_removal_masked")
REMOVAL_ARMS = ("removal_normal", "removal_masked")
NORMAL_ARMS = ("no_removal_normal", "removal_normal")
MASKED_ARMS = ("no_removal_masked", "removal_masked")

ENDPOINT = "late_transfer_split_log_loss_difference_in_differences_cycle_200"
MASKING_RULE = (
    "for cycles 110-199, skip an event when cells[i - 1] == held_cell and "
    "cells[i] == held_cell_flip_p; events in cycles 0-109 are unchanged"
)
RESIDUAL_STATE = (
    "only the target tag's outgoing temporal rows are deleted; co-occurrence "
    "counts, tag-frequency counts and event rows remain; no tombstones are "
    "written in any arm"
)

EXPECTED_ENGINE_VERSION = "0.18.0"
EXPECTED_MEMORY_CLASS = "organica.memory.MemoryService"
EXPECTED_SLEEP_CLASS = "organica.sleep.SleepService"
EXPECTED_RUNNER = "benchmarks.causal_sufficiency_regeneration_source"

PREREG_DOC = (REPO / "docs" /
              "CAUSAL-SUFFICIENCY-REGENERATION-SOURCE-PREREGISTRATION-2026-12-21.md")
GRANT_DOC = (REPO / "docs" /
             "AUTHORISATION-CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md")
ARTIFACT = REPO / "docs" / "causal_sufficiency_regeneration_source.json"
PARTS_DIR = (REPO / "docs" / "causal_sufficiency_regeneration_source" / "parts")
PAGE = REPO / "docs" / "CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md"

PART_KIND = "causal_sufficiency_regeneration_source_primary_cell"
ARTIFACT_KIND = "causal_sufficiency_regeneration_source"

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


def _outgoing_split_counts(mem: MemoryService, tag: str,
                           flip_tags: list[str]) -> dict[str, int]:
    total = _outgoing_count(mem, tag)
    flip = 0
    if flip_tags:
        placeholders = ",".join("?" for _ in flip_tags)
        row = mem._conn.execute(
            "SELECT COUNT(*) FROM precedes WHERE tag_from = ? "
            "AND tag_to IN (%s)" % placeholders,
            (tag, *flip_tags),
        ).fetchone()
        flip = int(row[0])
    return {"total": int(total), "held_flip_p": flip, "other": total - flip}


def _tombstone_count(mem: MemoryService) -> int:
    row = mem._conn.execute(
        "SELECT COUNT(*) FROM temporal_tombstones").fetchone()
    return int(row[0])


def _is_held_flip_p_event(world: dict, index: int) -> bool:
    if index <= 0:
        return False
    cells = world["cells"]
    if index >= len(cells):
        return False
    return (
        cells[index - 1] == world["held_cell"]
        and cells[index] == world["held_cell_flip_p"]
    )


def _train_range(world: dict, mem: MemoryService, sleep: SleepService,
                 start_cycle: int, end_cycle: int,
                 *, track_tag: str | None = None,
                 masked_continuation: bool = False,
                 record_masking: bool = False
                 ) -> tuple[Any, list[dict[str, int]], dict[str, int]]:
    events = world["events"]
    trainable = world["trainable"]
    events_per_cycle = world["config"]["events_per_cycle"]
    counts: list[dict[str, int]] = []
    stats = {
        "continuation_held_flip_p_events": 0,
        "trainable_held_flip_p_events": 0,
        "ingested_held_flip_p_events": 0,
        "skipped_held_flip_p_events": 0,
    }
    last_report = None
    for cycle in range(start_cycle, end_cycle):
        mem.current_cycle = cycle
        for j in range(events_per_cycle):
            idx = cycle * events_per_cycle + j
            if idx >= len(events):
                break
            is_held_flip = (
                _is_held_flip_p_event(world, idx) if record_masking else False
            )
            if record_masking and is_held_flip:
                stats["continuation_held_flip_p_events"] += 1
            if not trainable[idx]:
                continue
            if record_masking and is_held_flip:
                stats["trainable_held_flip_p_events"] += 1
            if record_masking and masked_continuation and is_held_flip:
                stats["skipped_held_flip_p_events"] += 1
                continue
            mem.store(events[idx], event_type="observe", source="env")
            if record_masking and is_held_flip:
                stats["ingested_held_flip_p_events"] += 1
        last_report = sleep.run_sleep_cycle()
        if track_tag is not None:
            counts.append({
                "sleep_cycle": cycle + 1,
                "count": _outgoing_count(mem, track_tag),
            })
    return last_report, counts, stats


def _world_digest(world: dict) -> str:
    payload = {
        "events": world["events"],
        "config": world["config"],
        "held_cell": world["held_cell"],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _vocabulary_sha256(vocab: list[str]) -> str:
    raw = json.dumps(vocab, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _diff(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return round(a - b, 6)


def _derived_contrasts(arm_results: dict[str, Any]) -> dict[str, float | None]:
    no_normal = arm_results["no_removal_normal"][
        "transfer_cycle_200"]["organica"].get("log_loss")
    removal_normal = arm_results["removal_normal"][
        "transfer_cycle_200"]["organica"].get("log_loss")
    no_masked = arm_results["no_removal_masked"][
        "transfer_cycle_200"]["organica"].get("log_loss")
    removal_masked = arm_results["removal_masked"][
        "transfer_cycle_200"]["organica"].get("log_loss")
    d_normal = _diff(removal_normal, no_normal)
    d_masked = _diff(removal_masked, no_masked)
    p_s = _diff(d_masked, d_normal)
    return {"D_normal": d_normal, "D_masked": d_masked, "P_s": p_s}


# ---------------------------------------------------------------------------
# Primary cells
# ---------------------------------------------------------------------------

def _run_primary_arm(world: dict, cycles: int, arm: str, target: str,
                     flip_tags: list[str],
                     vocab: list[str], base_rates: dict[str, float],
                     transfer_contexts: list[str],
                     transfer_observations: list[str],
                     baseline_transfer: dict[str, Any],
                     baseline_info: dict[str, Any]) -> dict[str, Any]:
    if arm not in ARMS:
        raise ValueError("unknown arm %r" % arm)
    is_masked = arm in MASKED_ARMS
    is_removal = arm in REMOVAL_ARMS

    db_path = _make_scratch_db("causal_regen_source_%s" % arm)
    mem = MemoryService(str(db_path))
    sleep = SleepService(mem)

    _train_range(world, mem, sleep, 0, REMOVAL_CYCLE)
    formation_observe_env = int(mem._conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'observe' "
        "AND source = 'env'"
    ).fetchone()[0])
    before_split = _outgoing_split_counts(mem, target, flip_tags)
    before = before_split["total"]

    removed = 0
    durable: bool | None
    if is_removal:
        durable = False
        removed = mem.remove_outgoing_temporal_edges(target, durable=False)
    else:
        durable = None

    post_removal_split = _outgoing_split_counts(mem, target, flip_tags)
    post_removal = post_removal_split["total"]
    tombstone_post = _tombstone_count(mem)

    cycle_110_prob = _organica_prob(mem, vocab, base_rates)
    cycle_110_organica = _evaluate(
        cycle_110_prob, transfer_contexts, transfer_observations, vocab)

    _, tracked_counts, masking_stats = _train_range(
        world, mem, sleep, REMOVAL_CYCLE, cycles, track_tag=target,
        masked_continuation=is_masked, record_masking=True)

    cycle_200_prob = _organica_prob(mem, vocab, base_rates)
    cycle_200_organica = _evaluate(
        cycle_200_prob, transfer_contexts, transfer_observations, vocab)

    final_split = _outgoing_split_counts(mem, target, flip_tags)
    final_target = final_split["total"]
    tombstone_final = _tombstone_count(mem)
    obs_rows = int(mem._conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'observe' "
        "AND source = 'env'"
    ).fetchone()[0])
    total_rows = int(mem._conn.execute(
        "SELECT COUNT(*) FROM events").fetchone()[0])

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
        "remove_tag": target if is_removal else None,
        "durable": durable,
        "masked_continuation": bool(is_masked),
        "edges_removed": int(removed),
        "edge_counts": {
            "before": int(before),
            "post_removal": int(post_removal),
            "final": int(final_target),
        },
        "target_outgoing_after_each_sleep_cycle": tracked_counts,
        "target_outgoing_by_destination": {
            "held_flip_p": {
                "cycle_110_before_removal": before_split["held_flip_p"],
                "cycle_110_post_removal": post_removal_split["held_flip_p"],
                "cycle_200": final_split["held_flip_p"],
            },
            "all_other_tags": {
                "cycle_110_before_removal": before_split["other"],
                "cycle_110_post_removal": post_removal_split["other"],
                "cycle_200": final_split["other"],
            },
        },
        "masking": {
            "masked_continuation": bool(is_masked),
            **masking_stats,
        },
        "tombstone_rows": {
            "post_removal": int(tombstone_post),
            "final": int(tombstone_final),
        },
        "rows": {
            "formation_observe_env": int(formation_observe_env),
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
        raise ValueError(
            "seed %s is not a regeneration-source primary seed" % seed)
    if replicate and seed != REPLICATE_SEED:
        raise ValueError("the regeneration-source replicate seed is %s"
                         % REPLICATE_SEED)
    if cycles != FULL_CYCLES:
        raise ValueError(
            "the regeneration-source protocol fixes cycles at %d, got %s"
            % (FULL_CYCLES, cycles))
    world = generate_compositional_world(seed=seed, cycles=cycles)
    target = sorted(world["held_cell_tags"])[0]
    flip_cell = world["held_cell_flip_p"]
    flip_tags = sorted(world["cell_tags"][flip_cell])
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
            world, cycles, arm, target, flip_tags, vocab, base_rates,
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
        "held_cell_flip_p": flip_cell,
        "held_flip_tags": flip_tags,
        "world_digest": _world_digest(world),
        "world_config": world["config"],
        "vocabulary_size": len(vocab),
        "vocabulary_sha256": _vocabulary_sha256(vocab),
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
        "kind": PART_KIND,
        "seed": seed_data["seed"],
        "arm": arm,
        "replicate": seed_data["replicate"],
        "cycles": seed_data["cycles"],
        "target_tag": seed_data["target_tag"],
        "target_cell": seed_data["target_cell"],
        "held_cell": seed_data["held_cell"],
        "held_cell_flip_p": seed_data["held_cell_flip_p"],
        "held_flip_tags": seed_data["held_flip_tags"],
        "world_digest": seed_data["world_digest"],
        "world_config": seed_data["world_config"],
        "vocabulary_size": seed_data["vocabulary_size"],
        "vocabulary_sha256": seed_data["vocabulary_sha256"],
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
        return "MASKING_INCREASES_EFFECT"
    if hi < -floor:
        return "MASKING_REDUCES_EFFECT"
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
        "MASKING_INCREASES_EFFECT": "NEW_EVIDENCE_REQUIRED",
        "MASKING_REDUCES_EFFECT": "NEW_EVIDENCE_OPPOSED",
        "NO_DIFFERENCE": "ORDINARY_REPETITION_SUFFICIENT",
        "UNRESOLVED": "INCONCLUSIVE",
    }[contrast_class]


def _part_problems(part: dict[str, Any], seed: int, arm: str,
                   replicate: bool, expected_sha: str,
                   expected_cycles: int) -> list[str]:
    label = "seed %s arm %s%s" % (
        seed, arm, " (replicate)" if replicate else "")
    problems: list[str] = []
    if part.get("kind") != PART_KIND:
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
    for field in ("target_tag", "target_cell", "held_cell",
                  "held_cell_flip_p", "held_flip_tags", "world_digest",
                  "world_config", "vocabulary_size", "vocabulary_sha256",
                  "process_id", "run_id"):
        if part.get(field) in (None, ""):
            problems.append("part %s is missing %s" % (label, field))
    result = part.get("arm_result")
    if not isinstance(result, dict):
        problems.append("part %s arm_result is not a JSON object" % label)
    elif result.get("arm") != arm:
        problems.append("part %s arm_result arm does not match" % label)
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
            "the regeneration-source protocol fixes cycles at %d, got %r"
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

    # ---- G7 floor first: G5 needs the floor ----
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

    pri_derived = _derived_contrasts(
        {arm: parts_by_seed[REPLICATE_SEED][arm]["arm_result"]
         for arm in ARMS})
    rep_derived = _derived_contrasts(
        {arm: replicate_parts[arm]["arm_result"] for arm in ARMS})
    for name in ("D_normal", "D_masked", "P_s"):
        pri_value = pri_derived[name]
        rep_value = rep_derived[name]
        derived_diff = (
            abs(rep_value - pri_value)
            if (rep_value is not None and pri_value is not None) else None
        )
        if derived_diff is None:
            rep_values_ok = False
        else:
            rep_diffs.append(derived_diff)
        rep_pairs.append({
            "kind": "derived_%s_cycle_200" % name,
            "primary": pri_value,
            "replicate": rep_value,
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
    g7_pass = bool(
        rep_values_ok and len(rep_diffs) == 11 and second_process)

    # ---- Seed rows ----
    seed_rows: list[dict[str, Any]] = []
    for seed in PRIMARY_SEEDS:
        arms = parts_by_seed[seed]
        ll = {
            arm: {
                "cycle_110": arms[arm]["arm_result"][
                    "transfer_cycle_110"]["organica"].get("log_loss"),
                "cycle_200": arms[arm]["arm_result"][
                    "transfer_cycle_200"]["organica"].get("log_loss"),
            }
            for arm in ARMS
        }
        d_normal_110 = _diff(
            ll["removal_normal"]["cycle_110"],
            ll["no_removal_normal"]["cycle_110"])
        d_masked_110 = _diff(
            ll["removal_masked"]["cycle_110"],
            ll["no_removal_masked"]["cycle_110"])
        d_normal_200 = _diff(
            ll["removal_normal"]["cycle_200"],
            ll["no_removal_normal"]["cycle_200"])
        d_masked_200 = _diff(
            ll["removal_masked"]["cycle_200"],
            ll["no_removal_masked"]["cycle_200"])
        primary_difference = _diff(d_masked_200, d_normal_200)
        schedule_main = _diff(
            ll["no_removal_masked"]["cycle_200"],
            ll["no_removal_normal"]["cycle_200"])

        meta = arms["removal_normal"]
        seed_rows.append({
            "seed": seed,
            "target_tag": meta["target_tag"],
            "target_cell": meta["target_cell"],
            "held_cell": meta["held_cell"],
            "held_cell_flip_p": meta["held_cell_flip_p"],
            "world_digest": meta["world_digest"],
            "log_loss": {
                arm: {
                    "cycle_110": ll[arm]["cycle_110"],
                    "cycle_200": ll[arm]["cycle_200"],
                }
                for arm in ARMS
            },
            "early_removal_effect": {
                "normal": d_normal_110,
                "masked": d_masked_110,
            },
            "late_removal_effect": {
                "normal": d_normal_200,
                "masked": d_masked_200,
            },
            "schedule_main_effect_cycle_200": schedule_main,
            "primary_difference": primary_difference,
            "edges_removed": {
                arm: arms[arm]["arm_result"]["edges_removed"]
                for arm in ARMS
            },
            "target_outgoing": {
                arm: {
                    "before": arms[arm]["arm_result"]["edge_counts"]["before"],
                    "post_removal": arms[arm]["arm_result"][
                        "edge_counts"]["post_removal"],
                    "final": arms[arm]["arm_result"]["edge_counts"]["final"],
                }
                for arm in ARMS
            },
            "target_outgoing_by_destination": {
                arm: arms[arm]["arm_result"][
                    "target_outgoing_by_destination"]
                for arm in ARMS
            },
            "masking": {
                arm: arms[arm]["arm_result"]["masking"] for arm in ARMS
            },
            "tombstone_rows": {
                arm: arms[arm]["arm_result"]["tombstone_rows"] for arm in ARMS
            },
            "rows": {
                arm: arms[arm]["arm_result"]["rows"] for arm in ARMS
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
        if part.get("harness_sha256") != _harness_sha256():
            part_build_problems.append(
                "%s harness_sha256 does not match the frozen harness" % label)
    g1_pass = bool(not build_problems and not part_build_problems)

    # ---- G2 removal_fired ----
    g2_details = []
    for row in seed_rows:
        results = row["arms"]
        ok = True
        for arm in ARMS:
            before = results[arm]["edge_counts"]["before"]
            post = results[arm]["edge_counts"]["post_removal"]
            removed = results[arm]["edges_removed"]
            if before < 1:
                ok = False
            if arm in NO_REMOVAL_ARMS and post != before:
                ok = False
            if arm in REMOVAL_ARMS and (post != 0 or removed != before):
                ok = False
        g2_details.append({
            **_gate_detail_common(row),
            "pass": bool(ok),
            "before": {
                arm: results[arm]["edge_counts"]["before"] for arm in ARMS
            },
            "post_removal": {
                arm: results[arm]["edge_counts"]["post_removal"]
                for arm in ARMS
            },
            "edges_removed": {
                arm: results[arm]["edges_removed"] for arm in ARMS
            },
        })
    g2_pass = all(d["pass"] for d in g2_details)

    # ---- G3 same_world_and_pre_continuation ----
    g3_details = []
    for row in seed_rows:
        seed = row["seed"]
        parts = parts_by_seed[seed]
        results = row["arms"]
        metadata_same = all(
            parts[arm].get(field) == parts["removal_normal"].get(field)
            for arm in ARMS
            for field in (
                "world_digest", "world_config", "target_tag", "target_cell",
                "held_cell", "held_cell_flip_p", "held_flip_tags",
                "vocabulary_size", "vocabulary_sha256")
        )
        before_counts = {
            arm: results[arm]["edge_counts"]["before"] for arm in ARMS
        }
        same_before = (
            len(set(before_counts.values())) == 1
            and all(isinstance(value, int) and not isinstance(value, bool)
                    and value >= 1 for value in before_counts.values())
        )
        no_removal_110 = {
            arm: row["log_loss"][arm]["cycle_110"]
            for arm in NO_REMOVAL_ARMS
        }
        removal_110 = {
            arm: row["log_loss"][arm]["cycle_110"]
            for arm in REMOVAL_ARMS
        }
        same_no_removal_early = (
            no_removal_110["no_removal_normal"] is not None
            and no_removal_110["no_removal_masked"] is not None
            and no_removal_110["no_removal_normal"]
            == no_removal_110["no_removal_masked"]
        )
        same_removal_early = (
            removal_110["removal_normal"] is not None
            and removal_110["removal_masked"] is not None
            and removal_110["removal_normal"]
            == removal_110["removal_masked"]
        )
        formation_counts = {
            arm: results[arm]["rows"]["formation_observe_env"] for arm in ARMS
        }
        total_counts = {
            arm: results[arm]["rows"]["observe_env"] for arm in ARMS
        }
        same_formation = (
            len(set(formation_counts.values())) == 1
            and all(isinstance(value, int) and not isinstance(value, bool)
                    and value > 0 for value in formation_counts.values())
        )
        same_normal_pair = (
            total_counts["no_removal_normal"]
            == total_counts["removal_normal"]
            and isinstance(total_counts["removal_normal"], int)
            and not isinstance(total_counts["removal_normal"], bool)
            and total_counts["removal_normal"] > 0
        )
        same_masked_pair = (
            total_counts["no_removal_masked"]
            == total_counts["removal_masked"]
            and isinstance(total_counts["removal_masked"], int)
            and not isinstance(total_counts["removal_masked"], bool)
            and total_counts["removal_masked"] > 0
        )
        no_removal_abs_diff = (
            round(abs(no_removal_110["no_removal_normal"]
                      - no_removal_110["no_removal_masked"]), 12)
            if (no_removal_110["no_removal_normal"] is not None
                and no_removal_110["no_removal_masked"] is not None)
            else None
        )
        removal_abs_diff = (
            round(abs(removal_110["removal_normal"]
                      - removal_110["removal_masked"]), 12)
            if (removal_110["removal_normal"] is not None
                and removal_110["removal_masked"] is not None)
            else None
        )
        ok = bool(
            metadata_same and same_before and same_no_removal_early
            and same_removal_early and same_formation
            and same_normal_pair and same_masked_pair)
        g3_details.append({
            **_gate_detail_common(row),
            "pass": ok,
            "same_world_metadata": bool(metadata_same),
            "target_rows_before": before_counts,
            "same_target_rows_before": bool(same_before),
            "cycle_110_no_removal": no_removal_110,
            "cycle_110_no_removal_abs_diff": no_removal_abs_diff,
            "cycle_110_removal": removal_110,
            "cycle_110_removal_abs_diff": removal_abs_diff,
            "observe_env_formation": formation_counts,
            "observe_env_total": total_counts,
            "same_formation_rows": bool(same_formation),
            "same_normal_pair_observe_rows": bool(same_normal_pair),
            "same_masked_pair_observe_rows": bool(same_masked_pair),
        })
    g3_pass = all(d["pass"] for d in g3_details)

    # ---- G4 masking_fired ----
    g4_details = []
    for row in seed_rows:
        masking = row["masking"]
        generated = {
            arm: masking[arm]["continuation_held_flip_p_events"]
            for arm in ARMS
        }
        trainable = {
            arm: masking[arm]["trainable_held_flip_p_events"]
            for arm in ARMS
        }
        ingested = {
            arm: masking[arm]["ingested_held_flip_p_events"]
            for arm in ARMS
        }
        skipped = {
            arm: masking[arm]["skipped_held_flip_p_events"]
            for arm in ARMS
        }
        total_ok = (
            len(set(generated.values())) == 1
            and len(set(trainable.values())) == 1
            and next(iter(generated.values())) >= 1
            and generated == trainable
        )
        total = next(iter(generated.values())) if generated else 0
        normal_ok = all(
            masking[arm]["masked_continuation"] is False
            and ingested[arm] >= 1
            and skipped[arm] == 0
            and ingested[arm] == total
            for arm in NORMAL_ARMS
        )
        masked_ok = all(
            masking[arm]["masked_continuation"] is True
            and ingested[arm] == 0
            and skipped[arm] >= 1
            and skipped[arm] == total
            for arm in MASKED_ARMS
        )
        ok = bool(total_ok and normal_ok and masked_ok)
        g4_details.append({
            **_gate_detail_common(row),
            "pass": ok,
            "generated_held_flip_p_events": generated,
            "trainable_held_flip_p_events": trainable,
            "ingested_held_flip_p_events": ingested,
            "skipped_held_flip_p_events": skipped,
            "masked_continuation": {
                arm: masking[arm]["masked_continuation"] for arm in ARMS
            },
        })
    g4_pass = all(d["pass"] for d in g4_details)

    # ---- G5 initial_effect_present ----
    early_deltas = [row["early_removal_effect"]["normal"]
                    for row in seed_rows]
    early_complete = all(value is not None for value in early_deltas)
    early_mean_unrounded = (
        sum(early_deltas) / len(early_deltas)
        if early_complete and early_deltas else None)
    early_positive = sum(1 for value in early_deltas
                         if value is not None and value > 0)
    g5_pass = bool(
        early_mean_unrounded is not None
        and early_mean_unrounded > floor
        and early_positive >= 4)

    # ---- G6 normal_regeneration_live ----
    normal_final_rows = {
        row["seed"]: row["arms"]["removal_normal"]["edge_counts"]["final"]
        for row in seed_rows
    }
    late_deltas = [row["late_removal_effect"]["normal"]
                   for row in seed_rows]
    late_complete = all(value is not None for value in late_deltas)
    late_mean_unrounded = (
        sum(late_deltas) / len(late_deltas)
        if late_complete and late_deltas else None)
    threshold = (0.5 * early_mean_unrounded
                 if early_mean_unrounded is not None else None)
    g6_pass = bool(
        all(isinstance(value, int) and not isinstance(value, bool)
            and value >= 1 for value in normal_final_rows.values())
        and len(normal_final_rows) == len(PRIMARY_SEEDS)
        and late_mean_unrounded is not None
        and threshold is not None
        and late_mean_unrounded < threshold)

    # ---- G8 endpoint_is_the_claim ----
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
    g8_pass = bool(endpoint_ok)

    # ---- G9 seed_axis_live ----
    digests = [row["world_digest"] for row in seed_rows]
    no_removal_late = [
        row["log_loss"]["no_removal_normal"]["cycle_200"]
        for row in seed_rows
    ]
    normal_early = [
        row["early_removal_effect"]["normal"] for row in seed_rows
    ]
    complete_axis = (
        all(value is not None for value in no_removal_late)
        and all(value is not None for value in normal_early)
        and all(digests)
    )
    distinct_digests = len(set(digests))
    distinct_late = (len(set(no_removal_late))
                     if complete_axis else 0)
    distinct_early = (len(set(normal_early))
                      if complete_axis else 0)
    g9_pass = bool(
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
            "harness_sha256": _harness_sha256(),
            "runner": EXPECTED_RUNNER,
        },
        "G2_removal_fired": {
            "pass": g2_pass, "details": g2_details,
        },
        "G3_same_world_and_pre_continuation": {
            "pass": g3_pass, "details": g3_details,
        },
        "G4_masking_fired": {
            "pass": g4_pass, "details": g4_details,
        },
        "G5_initial_effect_present": {
            "pass": g5_pass,
            "floor": round(floor, 12),
            "mean_cycle_110_normal_removal_effect": (
                round(early_mean_unrounded, 6)
                if early_mean_unrounded is not None else None),
            "positive_seeds": int(early_positive),
            "total_seeds": len(early_deltas),
            "per_seed_cycle_110_normal_removal_effect": early_deltas,
        },
        "G6_normal_regeneration_live": {
            "pass": g6_pass,
            "per_seed_removal_normal_final_target_rows": {
                str(seed): value
                for seed, value in normal_final_rows.items()
            },
            "mean_cycle_200_normal_removal_effect": (
                round(late_mean_unrounded, 6)
                if late_mean_unrounded is not None else None),
            "mean_cycle_110_normal_removal_effect": (
                round(early_mean_unrounded, 6)
                if early_mean_unrounded is not None else None),
            "recovery_threshold_half_early_mean": (
                round(threshold, 6) if threshold is not None else None),
            "per_seed_cycle_200_normal_removal_effect": late_deltas,
        },
        "G7_floor_measurable": {
            "pass": g7_pass,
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
        "G8_endpoint_is_the_claim": {
            "pass": g8_pass,
            "endpoint": ENDPOINT,
            "primary_cycle": PRIMARY_CYCLE,
            "basis": "transfer_split_log_loss_only",
        },
        "G9_seed_axis_live": {
            "pass": g9_pass,
            "primary_seeds": list(PRIMARY_SEEDS),
            "distinct_world_digests": distinct_digests,
            "distinct_no_removal_normal_cycle_200_log_losses":
                distinct_late,
            "distinct_normal_cycle_110_removal_effects": distinct_early,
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
        "kind": ARTIFACT_KIND,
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
        "masking_rule": MASKING_RULE,
        "residual_state": RESIDUAL_STATE,
        "seed_rows": seed_rows,
        "gates": gates,
        "contrast_p": contrast_p,
        "contrast_class": contrast_class,
        "floor": round(floor, 12),
        "block_label": block_label,
        "reading_rules": {
            "NEW_EVIDENCE_REQUIRED": (
                "lo > f: withholding the held-cell to flip-P transitions "
                "during continuation keeps the removal effect larger than "
                "under normal continuation beyond the floor; regeneration "
                "requires new presentations of those transitions."),
            "ORDINARY_REPETITION_SUFFICIENT": (
                "lo >= -f and hi <= f: the contrast is within the floor "
                "while masking was live; regeneration occurs without new "
                "presentations of those transitions."),
            "NEW_EVIDENCE_OPPOSED": (
                "hi < -f: withholding the transitions reduces the removal "
                "effect beyond the floor; the sign needs a new "
                "pre-registration."),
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
    lines.append("# Regeneration Source — Results")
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
    lines.append("- Bootstrap: %s replicates, seed `%s`." % (
        artifact["bootstrap_replicates"], artifact["bootstrap_seed"]))
    lines.append("- Arms: %s; %s cycles each; removal at the cycle-%s "
                 "boundary." % (
                     ", ".join(artifact["arms"]), artifact["cycles"],
                     artifact["removal_cycle"]))
    lines.append("- Masking rule: %s." % artifact["masking_rule"])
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
    lines.append("| G1 shipped_build_identity | %s | build problems=%s; part problems=%s; harness=%s |" % (
        "PASS" if g1["pass"] else "FAIL",
        len(g1["build_problems"]), len(g1["part_build_problems"]),
        g1["harness_sha256"]))
    g2 = gates["G2_removal_fired"]
    lines.append("| G2 removal_fired | %s | %s |" % (
        "PASS" if g2["pass"] else "FAIL",
        "; ".join(
            "seed %s: before=%s post=%s removed=%s" % (
                d["seed"],
                "/".join(str(d["before"][arm]) for arm in ARMS),
                "/".join(str(d["post_removal"][arm]) for arm in ARMS),
                "/".join(str(d["edges_removed"][arm]) for arm in ARMS))
            for d in g2["details"])))
    g3 = gates["G3_same_world_and_pre_continuation"]
    lines.append("| G3 same_world_and_pre_continuation | %s | %s |" % (
        "PASS" if g3["pass"] else "FAIL",
        "; ".join(
            "seed %s: metadata=%s target before=%s c110 no-removal diff=%s c110 removal diff=%s formation rows=%s total rows=%s" % (
                d["seed"], d["same_world_metadata"],
                "/".join(str(d["target_rows_before"][arm]) for arm in ARMS),
                d["cycle_110_no_removal_abs_diff"],
                d["cycle_110_removal_abs_diff"],
                "/".join(str(d["observe_env_formation"][arm])
                         for arm in ARMS),
                "/".join(str(d["observe_env_total"][arm])
                         for arm in ARMS))
            for d in g3["details"])))
    g4 = gates["G4_masking_fired"]
    lines.append("| G4 masking_fired | %s | %s |" % (
        "PASS" if g4["pass"] else "FAIL",
        "; ".join(
            "seed %s: generated=%s ingested=%s skipped=%s" % (
                d["seed"],
                "/".join(str(d["generated_held_flip_p_events"][arm])
                         for arm in ARMS),
                "/".join(str(d["ingested_held_flip_p_events"][arm])
                         for arm in ARMS),
                "/".join(str(d["skipped_held_flip_p_events"][arm])
                         for arm in ARMS))
            for d in g4["details"])))
    g5 = gates["G5_initial_effect_present"]
    lines.append("| G5 initial_effect_present | %s | mean cycle-110 normal effect=%s; positive=%s/%s; floor=%s |" % (
        "PASS" if g5["pass"] else "FAIL",
        g5["mean_cycle_110_normal_removal_effect"],
        g5["positive_seeds"], g5["total_seeds"], g5["floor"]))
    g6 = gates["G6_normal_regeneration_live"]
    lines.append("| G6 normal_regeneration_live | %s | final target rows=%s; mean c200 normal effect=%s < %s |" % (
        "PASS" if g6["pass"] else "FAIL",
        "/".join(
            str(g6["per_seed_removal_normal_final_target_rows"][str(seed)])
            for seed in artifact["seeds"]),
        g6["mean_cycle_200_normal_removal_effect"],
        g6["recovery_threshold_half_early_mean"]))
    g7 = gates["G7_floor_measurable"]
    lines.append("| G7 floor_measurable | %s | second process=%s; largest diff=%s; floor=%s |" % (
        "PASS" if g7["pass"] else "FAIL", g7["second_process"],
        g7["largest_abs_replicate_diff"], g7["floor"]))
    g8 = gates["G8_endpoint_is_the_claim"]
    lines.append("| G8 endpoint_is_the_claim | %s | endpoint=%s at cycle %s (%s) |" % (
        "PASS" if g8["pass"] else "FAIL", g8["endpoint"],
        g8["primary_cycle"], g8["basis"]))
    g9 = gates["G9_seed_axis_live"]
    lines.append("| G9 seed_axis_live | %s | distinct digests=%s; distinct no-removal-normal c200=%s; distinct normal c110 deltas=%s |" % (
        "PASS" if g9["pass"] else "FAIL",
        g9["distinct_world_digests"],
        g9["distinct_no_removal_normal_cycle_200_log_losses"],
        g9["distinct_normal_cycle_110_removal_effects"]))
    lines.append("")
    lines.append("## Per-seed results")
    lines.append("")
    lines.append("| seed | target | LL no_removal_normal c110/c200 | LL removal_normal c110/c200 | LL no_removal_masked c110/c200 | LL removal_masked c110/c200 | D_normal c200 | D_masked c200 | P_s | schedule main c200 | final target rows normal/masked removal |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for row in artifact["seed_rows"]:
        ll = row["log_loss"]
        lines.append("| %s | %s | %s / %s | %s / %s | %s / %s | %s / %s | %s | %s | %s | %s | %s / %s |" % (
            row["seed"], row["target_tag"],
            ll["no_removal_normal"]["cycle_110"],
            ll["no_removal_normal"]["cycle_200"],
            ll["removal_normal"]["cycle_110"],
            ll["removal_normal"]["cycle_200"],
            ll["no_removal_masked"]["cycle_110"],
            ll["no_removal_masked"]["cycle_200"],
            ll["removal_masked"]["cycle_110"],
            ll["removal_masked"]["cycle_200"],
            row["late_removal_effect"]["normal"],
            row["late_removal_effect"]["masked"],
            row["primary_difference"],
            row["schedule_main_effect_cycle_200"],
            row["arms"]["removal_normal"]["edge_counts"]["final"],
            row["arms"]["removal_masked"]["edge_counts"]["final"]))
    lines.append("")
    lines.append("## Secondary counts")
    lines.append("")
    lines.append("| seed | arm | target rows before/post/final | rows to flip-P c110 before/post, c200 | rows to other tags c110 before/post, c200 | edges removed | observe rows formation/total | event rows total | tombstones final |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for row in artifact["seed_rows"]:
        for arm in ARMS:
            result = row["arms"][arm]
            by_dest = result["target_outgoing_by_destination"]
            flip = by_dest["held_flip_p"]
            other = by_dest["all_other_tags"]
            lines.append("| %s | %s | %s / %s / %s | %s / %s, %s | %s / %s, %s | %s | %s / %s | %s | %s |" % (
                row["seed"], arm,
                result["edge_counts"]["before"],
                result["edge_counts"]["post_removal"],
                result["edge_counts"]["final"],
                flip["cycle_110_before_removal"],
                flip["cycle_110_post_removal"],
                flip["cycle_200"],
                other["cycle_110_before_removal"],
                other["cycle_110_post_removal"],
                other["cycle_200"],
                result["edges_removed"],
                result["rows"]["formation_observe_env"],
                result["rows"]["observe_env"],
                result["rows"]["events_total"],
                result["tombstone_rows"]["final"]))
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
    for label in ("NEW_EVIDENCE_REQUIRED",
                  "ORDINARY_REPETITION_SUFFICIENT",
                  "NEW_EVIDENCE_OPPOSED", "INCONCLUSIVE", "VOID"):
        lines.append("- **`%s`** — %s" % (
            label, artifact["reading_rules"][label]))
    lines.append("")
    lines.append("## Limits")
    lines.append("")
    lines.append("No capability, transfer, retention or general engine claim "
                 "follows from any label. The block measures one world "
                 "family, one engine build, five primary seeds, one "
                 "continuation schedule contrast and one removal point. "
                 "Structural counts are used only in the gates and are "
                 "never the primary endpoint. The block does not change the "
                 "frozen regeneration pre-registration, harness or results.")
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
                 "endpoint", "masking_rule", "residual_state", "seed_rows",
                 "gates", "contrast_p", "contrast_class", "floor",
                 "block_label", "reading_rules"),
                problems)
        except Exception as exc:
            problems.append("could not recompute block: %s" % exc)

    if not PAGE.exists():
        problems.append("missing page %s" % PAGE)
    else:
        try:
            if PAGE.read_text(encoding="utf-8") != _render_page(artifact):
                problems.append("page does not match the rendered artifact")
        except Exception as exc:
            problems.append("could not render page for comparison: %s" % exc)
    return problems


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true",
                        help="run one primary seed and write its four parts")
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
            print("causal-sufficiency regeneration-source check: FAILED")
            for problem in problems:
                print(" - %s" % problem)
            return 1
        print("causal-sufficiency regeneration-source check: ok")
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
        print("BLOCKED: the regeneration-source protocol fixes cycles at %d."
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
        print("causal-sufficiency regeneration-source: %s"
              % artifact.get("block_label"))
        return 0

    if args.measure:
        if args.seed not in PRIMARY_SEEDS:
            print("BLOCKED: seed %s is not a regeneration-source primary "
                  "seed." % args.seed, file=sys.stderr)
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

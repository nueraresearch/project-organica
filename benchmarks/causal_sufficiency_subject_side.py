"""Subject-side causal-sufficiency experiment for Organica.

Companion to benchmarks/causal_sufficiency_ablation.py, which removes a tag's
outgoing temporal edges from the *readout* (instrument side).  This module
removes them from the *organism's stored state* and continues training, so
that consolidation, decay and regeneration can act on the gap.  It tests the
mechanism, not the instrument (rule 22).

Pre-registration: docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md
Protocol: docs/CAUSAL-SUFFICIENCY-PROTOCOL.md

It does not change any engine file.  It uses a scratch database only.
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

from organica.memory import MemoryService  # noqa: E402
from organica.sleep import SleepService  # noqa: E402
from benchmarks.acquisition_compositional import (  # noqa: E402
    generate_compositional_world,
    EVENTS_PER_CYCLE,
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

FAST_CYCLES = 40
FULL_CYCLES = PHASE_TRANSFER[1]  # 200
REMOVAL_CYCLE = PHASE_ACQUISITION[1]  # 110

PRIMARY_SEEDS = (20261100, 20261101, 20261102, 20261103, 20261104)
ARMS = ("control", "intervention", "sham")
REPLICATE_SEED = 20261100

BOOTSTRAP_REPLICATES = 10000
BOOTSTRAP_SEED = 20261217
FLOOR_RESOLUTION = 1e-6

ENDPOINT = "transfer_split_log_loss"
RESIDUAL_STATE = (
    "temporal edges removed for the removed tag; co-occurrence counts, "
    "tag-frequency counts, and event rows retained"
)

GRANT_DOC = REPO / "docs" / "AUTHORISATION-CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md"
PREREG_DOC = REPO / "docs" / "CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md"
ARTIFACT = REPO / "docs" / "causal_sufficiency_subject_side.json"
PARTS_DIR = REPO / "docs" / "causal_sufficiency_subject_side" / "parts"
PAGE = REPO / "docs" / "CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md"


def _grant_present() -> bool:
    return GRANT_DOC.exists()


def _prereg_sha256() -> str:
    return hashlib.sha256(PREREG_DOC.read_bytes()).hexdigest()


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


def _run_arm(world: dict, cycles: int, remove_tag: str | None,
             target: str, sham: str, vocab: list[str],
             base_rates: dict[str, float],
             transfer_contexts: list[str],
             transfer_observations: list[str],
             baseline_transfer: dict[str, Any]) -> dict[str, Any]:
    db_path = _make_scratch_db("causal_subject")
    mem = MemoryService(str(db_path))
    sleep = SleepService(mem)

    removal_cycle = min(REMOVAL_CYCLE, cycles)
    _train_range(world, mem, sleep, 0, removal_cycle)

    before_target = _outgoing_count(mem, target)
    before_sham = _outgoing_count(mem, sham)

    removed_count = 0
    if remove_tag is not None:
        removed_count = _remove_outgoing(mem, remove_tag)

    post_target = _outgoing_count(mem, target)
    post_sham = _outgoing_count(mem, sham)

    # Early time-course point: the predictor retained immediately after removal
    # at the cycle-110 boundary, before any continuation.
    early_org_prob = _organica_prob(mem, vocab, base_rates)
    early_organica = _evaluate(early_org_prob, transfer_contexts,
                               transfer_observations, vocab)

    last_report = None
    if removal_cycle < cycles:
        last_report = _train_range(world, mem, sleep, removal_cycle, cycles)

    final_org_prob = _organica_prob(mem, vocab, base_rates)
    final_organica = _evaluate(final_org_prob, transfer_contexts,
                               transfer_observations, vocab)

    final_target = _outgoing_count(mem, target)
    final_sham = _outgoing_count(mem, sham)

    obs_rows = mem._conn.execute(
        "SELECT COUNT(*) FROM events WHERE event_type = 'observe' AND source = 'env'"
    ).fetchone()[0]
    total_rows = mem._conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    live_beliefs = len(last_report.hypotheses) if last_report is not None else 0
    live_theories = len(last_report.theories) if last_report is not None else 0
    last_cycle = last_report.cycle if last_report is not None else None

    mem.close()

    return {
        "ok": True,
        "database": str(db_path),
        "remove_tag": remove_tag,
        "edges_removed": int(removed_count),
        "edge_counts": {
            "target": {"before": before_target, "post_removal": post_target,
                       "final": final_target},
            "sham": {"before": before_sham, "post_removal": post_sham,
                     "final": final_sham},
        },
        "rows": {
            "observe_env": int(obs_rows),
            "events_total": int(total_rows),
        },
        "transfer": {
            "organica": final_organica,
            "baseline": baseline_transfer,
            "margin_baseline_minus_organica": (
                round(baseline_transfer["log_loss"] - final_organica["log_loss"], 6)
                if (baseline_transfer["log_loss"] is not None
                    and final_organica["log_loss"] is not None) else None),
        },
        "early_transfer": {
            "organica": early_organica,
            "baseline": baseline_transfer,
        },
        "live_beliefs": int(live_beliefs),
        "live_theories": int(live_theories),
        "last_cycle": last_cycle,
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
    }


def run_seed(seed: int, cycles: int = FULL_CYCLES,
             replicate: bool = False) -> dict[str, Any]:
    world_cycles = max(cycles, FAST_CYCLES)
    world = generate_compositional_world(seed=seed, cycles=world_cycles)

    target, sham, held_cell, opp_cell = _target_and_sham(world)
    vocab = sorted(set(tag for event in world["events"] for tag in event.split()))

    formation_cycles = min(cycles, PHASE_ACQUISITION[1])
    formation_end = formation_cycles * EVENTS_PER_CYCLE
    formation_rows = [world["events"][i] for i in range(formation_end)
                      if world["trainable"][i]]
    base_rates = _base_rates(formation_rows, vocab)
    baseline_prob, baseline_info = _tuned_bigram(formation_rows, vocab)

    transfer_start, transfer_end = PHASE_TRANSFER
    transfer_indices = _indices(world, transfer_start, min(transfer_end, cycles))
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
        arms_result[arm] = _run_arm(
            world, cycles, remove_tag, target, sham, vocab, base_rates,
            transfer_contexts, transfer_observations, baseline_transfer,
        )

    c_ll = arms_result["control"]["transfer"]["organica"]["log_loss"]
    i_ll = arms_result["intervention"]["transfer"]["organica"]["log_loss"]
    s_ll = arms_result["sham"]["transfer"]["organica"]["log_loss"]
    causal_delta = round(i_ll - c_ll, 6) if (i_ll is not None and c_ll is not None) else None
    sham_delta = round(s_ll - c_ll, 6) if (s_ll is not None and c_ll is not None) else None
    causal_minus_sham = (
        round(causal_delta - sham_delta, 6)
        if (causal_delta is not None and sham_delta is not None) else None)

    ec_ll = arms_result["control"]["early_transfer"]["organica"]["log_loss"]
    ei_ll = arms_result["intervention"]["early_transfer"]["organica"]["log_loss"]
    es_ll = arms_result["sham"]["early_transfer"]["organica"]["log_loss"]
    early_causal_delta = round(ei_ll - ec_ll, 6) if (ei_ll is not None and ec_ll is not None) else None
    early_sham_delta = round(es_ll - ec_ll, 6) if (es_ll is not None and ec_ll is not None) else None

    return {
        "ok": True,
        "seed": seed,
        "cycles": cycles,
        "replicate": bool(replicate),
        "world_cycles": world_cycles,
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
        "causal_minus_sham": causal_minus_sham,
        "early_causal_delta": early_causal_delta,
        "early_sham_delta": early_sham_delta,
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
    }


# ---------------------------------------------------------------------------
# Artifact, gates, contrast and time course
# ---------------------------------------------------------------------------

def _part_path(seed: int, arm: str, replicate: bool) -> Path:
    suffix = "__replicate" if replicate else ""
    return PARTS_DIR / f"seed_{seed}__{arm}{suffix}.json"


def _write_part(seed_data: dict[str, Any], arm: str) -> Path:
    from benchmarks import engine_stamp

    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    part = {
        "kind": "causal_sufficiency_subject_side_cell",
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
        "arm_result": seed_data["arms"][arm],
    }
    part = engine_stamp.stamp(part)
    path = _part_path(seed_data["seed"], arm, seed_data["replicate"])
    with path.open("w", encoding="utf-8") as handle:
        json.dump(part, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return path


def _load_parts() -> dict[tuple[int, str, bool], dict[str, Any]]:
    parts: dict[tuple[int, str, bool], dict[str, Any]] = {}
    if not PARTS_DIR.exists():
        return parts
    for path in sorted(PARTS_DIR.glob("seed_*__*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        key = (int(data["seed"]), str(data["arm"]), bool(data["replicate"]))
        parts[key] = data
    return parts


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


def evaluate_block(parts: dict[tuple[int, str, bool], dict[str, Any]],
                   cycles: int = FULL_CYCLES) -> dict[str, Any]:
    primary_seeds = list(PRIMARY_SEEDS)
    seeds: dict[int, dict[str, Any]] = {}
    for seed in primary_seeds:
        arms = {}
        for arm in ARMS:
            key = (seed, arm, False)
            if key not in parts:
                raise ValueError(f"missing primary part {key}")
            if parts[key].get("cycles") != cycles:
                raise ValueError(
                    f"part {key} has cycles {parts[key].get('cycles')!r}, "
                    f"expected {cycles}")
            arms[arm] = parts[key]
        seeds[seed] = arms
    for arm in ARMS:
        key = (REPLICATE_SEED, arm, True)
        if key in parts and parts[key].get("cycles") != cycles:
            raise ValueError(
                f"part {key} has cycles {parts[key].get('cycles')!r}, "
                f"expected {cycles}")

    seed_rows = []
    for seed in primary_seeds:
        arms = seeds[seed]
        c_ll = arms["control"]["arm_result"]["transfer"]["organica"]["log_loss"]
        i_ll = arms["intervention"]["arm_result"]["transfer"]["organica"]["log_loss"]
        s_ll = arms["sham"]["arm_result"]["transfer"]["organica"]["log_loss"]
        ec_ll = arms["control"]["arm_result"]["early_transfer"]["organica"]["log_loss"]
        ei_ll = arms["intervention"]["arm_result"]["early_transfer"]["organica"]["log_loss"]
        es_ll = arms["sham"]["arm_result"]["early_transfer"]["organica"]["log_loss"]
        causal_delta = round(i_ll - c_ll, 6) if (i_ll is not None and c_ll is not None) else None
        sham_delta = round(s_ll - c_ll, 6) if (s_ll is not None and c_ll is not None) else None
        early_causal = round(ei_ll - ec_ll, 6) if (ei_ll is not None and ec_ll is not None) else None
        early_sham = round(es_ll - ec_ll, 6) if (es_ll is not None and ec_ll is not None) else None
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
            "early_log_loss_control": ec_ll,
            "early_log_loss_intervention": ei_ll,
            "early_log_loss_sham": es_ll,
            "causal_delta": causal_delta,
            "sham_delta": sham_delta,
            "contrast_c": (
                round(causal_delta - sham_delta, 6)
                if (causal_delta is not None and sham_delta is not None) else None),
            "early_causal_delta": early_causal,
            "early_sham_delta": early_sham,
            "edges_removed": arms["intervention"]["arm_result"]["edges_removed"],
            "live_beliefs": {
                arm: arms[arm]["arm_result"]["live_beliefs"] for arm in ARMS},
            "live_theories": {
                arm: arms[arm]["arm_result"]["live_theories"] for arm in ARMS},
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
        same = len(set(counts.values())) == 1
        g2_details.append({
            "seed": row["seed"], "pass": bool(same),
            "observe_env": counts, "events_total": total,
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

    # ---- G4 seeds_live ----
    causal_values = [row["causal_delta"] for row in seed_rows]
    complete_causal = (
        len(causal_values) == len(seed_rows)
        and all(value is not None for value in causal_values))
    varies = complete_causal and len(set(causal_values)) > 1
    live_ok = all(
        row["live_beliefs"][arm] >= 1 and row["live_theories"][arm] >= 1
        for row in seed_rows for arm in ARMS)
    live_beliefs_min = min(row["live_beliefs"][arm]
                           for row in seed_rows for arm in ARMS)
    live_theories_min = min(row["live_theories"][arm]
                            for row in seed_rows for arm in ARMS)
    g4_pass = bool(varies and live_ok)

    # ---- G5 floor_measurable ----
    replicate_rows = []
    rep_diffs: list[float] = []
    rep_present = True
    for arm in ARMS:
        key = (REPLICATE_SEED, arm, True)
        if key not in parts:
            rep_present = False
            replicate_rows.append({"arm": arm, "present": False})
            continue
        rep_ll = parts[key]["arm_result"]["transfer"]["organica"]["log_loss"]
        pri_ll = parts[(REPLICATE_SEED, arm, False)]["arm_result"]["transfer"]["organica"]["log_loss"]
        diff = abs(rep_ll - pri_ll) if (rep_ll is not None and pri_ll is not None) else None
        if diff is not None:
            rep_diffs.append(diff)
        replicate_rows.append({
            "arm": arm, "present": True,
            "primary_log_loss": pri_ll, "replicate_log_loss": rep_ll,
            "abs_diff": round(diff, 12) if diff is not None else None,
        })
    # Delta replicate differences (seed 20261100 only)
    delta_diff = None
    if rep_present:
        pri_c = parts[(REPLICATE_SEED, "control", False)]["arm_result"]["transfer"]["organica"]["log_loss"]
        pri_i = parts[(REPLICATE_SEED, "intervention", False)]["arm_result"]["transfer"]["organica"]["log_loss"]
        pri_s = parts[(REPLICATE_SEED, "sham", False)]["arm_result"]["transfer"]["organica"]["log_loss"]
        rep_c = parts[(REPLICATE_SEED, "control", True)]["arm_result"]["transfer"]["organica"]["log_loss"]
        rep_i = parts[(REPLICATE_SEED, "intervention", True)]["arm_result"]["transfer"]["organica"]["log_loss"]
        rep_s = parts[(REPLICATE_SEED, "sham", True)]["arm_result"]["transfer"]["organica"]["log_loss"]
        pairs = [(pri_c, rep_c), (pri_i, rep_i), (pri_s, rep_s)]
        if all(value is not None for value in (pri_c, pri_i, rep_c, rep_i)):
            pairs.append((pri_i - pri_c, rep_i - rep_c))
        if all(value is not None for value in (pri_c, pri_s, rep_c, rep_s)):
            pairs.append((pri_s - pri_c, rep_s - rep_c))
        diffs = [abs(a - b) for a, b in pairs
                 if a is not None and b is not None]
        delta_diff = max(diffs) if diffs else None
    max_diff = max(rep_diffs + ([delta_diff] if delta_diff is not None else []), default=0.0)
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
        and all(row["arms"][arm]["endpoint"] == ENDPOINT
                for row in seed_rows for arm in ARMS))
    g6_pass = bool(endpoint_ok)

    # ---- G7 residual_state_named ----
    g7_pass = all(
        row["arms"][arm]["residual_state"] == RESIDUAL_STATE
        for row in seed_rows for arm in ARMS)

    gates = {
        "G1_intervention_fired": {"pass": g1_pass, "details": g1_details},
        "G2_single_variable": {"pass": g2_pass, "details": g2_details},
        "G3_target_sham_distinct": {"pass": g3_pass, "details": g3_details},
        "G4_seeds_live": {
            "pass": g4_pass,
            "varies": bool(varies),
            "causal_deltas": causal_values,
            "live_ok": bool(live_ok),
            "live_beliefs_min": int(live_beliefs_min),
            "live_theories_min": int(live_theories_min),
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
        contrast_class = _contrast_class(contrast["lo"], contrast["hi"], floor)

    early_values = [row["early_causal_delta"] for row in seed_rows
                    if row["early_causal_delta"] is not None]
    late_values = [row["causal_delta"] for row in seed_rows
                   if row["causal_delta"] is not None]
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
        "kind": "causal_sufficiency_subject_side",
        "status": "RUN",
        "prereg": str(PREREG_DOC.relative_to(REPO)),
        "prereg_sha256": _prereg_sha256(),
        "grant": str(GRANT_DOC.relative_to(REPO)),
        "seeds": list(PRIMARY_SEEDS),
        "arms": list(ARMS),
        "cycles": cycles,
        "removal_cycle": REMOVAL_CYCLE,
        "transfer_split": list(PHASE_TRANSFER),
        "endpoint": ENDPOINT,
        "residual_state": RESIDUAL_STATE,
        "seed_rows": seed_rows,
        "gates": gates,
        "contrast_c": contrast,
        "contrast_class": contrast_class,
        "floor": round(floor, 12),
        "time_course": {
            "early_mean_causal_delta": early_mean,
            "late_mean_causal_delta": late_mean,
            "per_seed_early_causal_delta": [
                {"seed": row["seed"], "early_causal_delta": row["early_causal_delta"]}
                for row in seed_rows],
            "class": tc_class,
        },
        "block_label": block_label,
        "ambiguities": [
            "G2: 'same number of event rows on the same stimulus' is read as the "
            "world observation rows ingested (event_type='observe', source='env'); "
            "total event rows include sleep-stored candidate payloads and are recorded "
            "descriptively, not gated.",
            "G5: '1 item' is read as one unit in the reported sixth decimal of log loss "
            "(1e-6 nats); the floor is max(1e-6, largest absolute replicate difference "
            "across arm log losses and derived deltas).",
            "Time course: the early/late causal deltas used for the class are the means "
            "over the 5 seeds; per-seed values are recorded.",
        ],
    }


def _render_page(artifact: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Subject-Side Causal-Sufficiency — Results")
    lines.append("")
    lines.append("**Status:** RUN. **Block label:** `%s`." % artifact["block_label"])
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
    lines.append("- Seeds: %s." % ", ".join("`%s`" % s for s in artifact["seeds"]))
    lines.append("- Arms: %s; %s cycles each; removal at the cycle-%s boundary." % (
        ", ".join(artifact["arms"]), artifact["cycles"], artifact["removal_cycle"]))
    lines.append("- Evaluation split: cycles %s–%s; endpoint: %s." % (
        artifact["transfer_split"][0], artifact["transfer_split"][1] - 1,
        artifact["endpoint"]))
    lines.append("- Residual state: %s." % artifact["residual_state"])
    lines.append("")
    lines.append("## Gates")
    lines.append("")
    lines.append("| gate | pass | evidence |")
    lines.append("|---|---|---|")
    gates = artifact["gates"]
    g1 = gates["G1_intervention_fired"]
    g1_line = "; ".join(
        "seed %s: intervention target %s→%s, sham target %s→%s" % (
            d["seed"], d["intervention_target_before"], d["intervention_target_post"],
            d["sham_target_before"], d["sham_target_post"])
        for d in g1["details"])
    lines.append("| G1 intervention_fired | %s | %s |" % (
        "PASS" if g1["pass"] else "FAIL", g1_line))
    g2 = gates["G2_single_variable"]
    g2_line = "; ".join(
        "seed %s: %s" % (d["seed"],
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
    g4 = gates["G4_seeds_live"]
    lines.append("| G4 seeds_live | %s | causal deltas vary=%s %s; live beliefs min=%s, live theories min=%s; all arms >=1=%s |" % (
        "PASS" if g4["pass"] else "FAIL", g4["varies"],
        g4["causal_deltas"], g4["live_beliefs_min"],
        g4["live_theories_min"], g4["live_ok"]))
    g5 = gates["G5_floor_measurable"]
    rep_line = "; ".join(
        "%s diff %s" % (r["arm"], r["abs_diff"]) for r in g5["replicates"]
        if r.get("present"))
    lines.append("| G5 floor_measurable | %s | seed %s replicate: %s; largest diff %s; floor %s |" % (
        "PASS" if g5["pass"] else "FAIL", g5["replicate_seed"], rep_line,
        g5["largest_abs_replicate_diff"], g5["floor"]))
    g6 = gates["G6_endpoint_is_the_claim"]
    lines.append("| G6 endpoint_is_the_claim | %s | endpoint=%s; contrast uses transfer log loss only |" % (
        "PASS" if g6["pass"] else "FAIL", g6["endpoint"]))
    g7 = gates["G7_residual_state_named"]
    lines.append("| G7 residual_state_named | %s | %s |" % (
        "PASS" if g7["pass"] else "FAIL", g7["residual_state"]))
    lines.append("")
    lines.append("## Contrast C (causal vs sham, paired over 5 seeds)")
    lines.append("")
    lines.append("| seed | control LL | intervention LL | sham LL | causal delta | sham delta | C | early causal delta | live beliefs | live theories |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for row in artifact["seed_rows"]:
        lb = "/".join(str(row["live_beliefs"][a]) for a in ARMS)
        lt = "/".join(str(row["live_theories"][a]) for a in ARMS)
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            row["seed"], row["log_loss_control"], row["log_loss_intervention"],
            row["log_loss_sham"], row["causal_delta"], row["sham_delta"],
            row["contrast_c"], row["early_causal_delta"], lb, lt))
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
    lines.append("- Early (cycle-110) mean causal delta: %s." % tc["early_mean_causal_delta"])
    lines.append("- Late (cycle-200) mean causal delta: %s." % tc["late_mean_causal_delta"])
    lines.append("- Time-course class: `%s`." % tc["class"])
    lines.append("")
    lines.append("## Interpretations recorded before reading the result")
    lines.append("")
    for note in artifact.get("ambiguities", []):
        lines.append("- %s" % note)
    lines.append("")
    lines.append("## Limits")
    lines.append("")
    lines.append("A positive result is an in-process direction, not a claim about the "
                 "shipped organism (pre-registration §14). The experiment measures one "
                 "world family, one stimulus and one engine build. Residual state "
                 "(co-occurrence, tag-frequency and event rows) is retained.")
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


def check() -> list[str]:
    problems: list[str] = []
    if not GRANT_DOC.exists():
        problems.append("missing grant document %s" % GRANT_DOC)
    if not PREREG_DOC.exists():
        problems.append("missing pre-registration %s" % PREREG_DOC)
    if not ARTIFACT.exists():
        problems.append("missing artifact %s" % ARTIFACT)
        return problems
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    expected_sha = _prereg_sha256()
    if artifact.get("prereg_sha256") != expected_sha:
        problems.append("artifact prereg_sha256 does not match the pre-registration")
    parts = _load_parts()
    for key, part in sorted(parts.items()):
        if part.get("prereg_sha256") != expected_sha:
            problems.append("part %s prereg_sha256 does not match the pre-registration" % (key,))
        if part.get("cycles") != artifact.get("cycles"):
            problems.append("part %s cycles do not match the artifact" % (key,))
    for seed in PRIMARY_SEEDS:
        for arm in ARMS:
            if (seed, arm, False) not in parts:
                problems.append("missing primary part seed %s arm %s" % (seed, arm))
    for arm in ARMS:
        if (REPLICATE_SEED, arm, True) not in parts:
            problems.append("missing replicate part seed %s arm %s" % (REPLICATE_SEED, arm))
    if not PAGE.exists():
        problems.append("missing page %s" % PAGE)
    try:
        recomputed = evaluate_block(parts, cycles=int(artifact.get("cycles", FULL_CYCLES)))
        for field in (
            "kind", "status", "prereg", "prereg_sha256", "grant", "seeds", "arms",
            "cycles", "removal_cycle", "transfer_split", "endpoint",
            "residual_state", "seed_rows", "gates", "contrast_c",
            "contrast_class", "floor", "time_course", "block_label", "ambiguities",
        ):
            if recomputed.get(field) != artifact.get(field):
                problems.append("artifact %s does not match recomputed parts" % field)
    except Exception as exc:  # pragma: no cover - defensive
        problems.append("could not recompute block: %s" % exc)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true",
                        help="run one seed and write its per-cell parts")
    parser.add_argument("--finish", action="store_true",
                        help="evaluate gates/contrast from parts and write artifact + page")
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
            print("causal-sufficiency subject-side check: FAILED")
            for problem in problems:
                print(" - %s" % problem)
            return 1
        print("causal-sufficiency subject-side check: ok")
        return 0

    if args.render:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        render_page(artifact)
        print("rendered %s" % PAGE)
        return 0

    if not _grant_present():
        msg = ("BLOCKED: no dated grant found at %s. The pre-registration "
               "requires a dated grant before any cell runs." % GRANT_DOC)
        print(msg, file=sys.stderr)
        return 2

    if args.finish:
        parts = _load_parts()
        artifact = evaluate_block(parts, cycles=args.cycles)
        artifact = _write_artifact(artifact)
        render_page(artifact)
        print("causal-sufficiency subject-side: %s" % artifact["block_label"])
        return 0

    if args.measure:
        result = run_seed(seed=args.seed, cycles=args.cycles,
                          replicate=args.replicate)
        paths = [_write_part(result, arm) for arm in ARMS]
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("measured seed %s (replicate=%s); wrote %d parts" % (
                args.seed, args.replicate, len(paths)))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

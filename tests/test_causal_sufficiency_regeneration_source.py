"""Tests for benchmarks/causal_sufficiency_regeneration_source.py.

The tests use synthetic parts only. No primary cell runs.
LAYER = "synthetic"
"""

from __future__ import annotations

LAYER = "synthetic"

import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from benchmarks import engine_stamp  # noqa: E402
from benchmarks import causal_sufficiency_regeneration_source as m  # noqa: E402


# ---------------------------------------------------------------------------
# Synthetic fixtures
# ---------------------------------------------------------------------------

def _grant_file(tmp_path: Path, monkeypatch) -> Path:
    doc = tmp_path / "grant-regeneration-source.md"
    doc.write_text(
        "Dated 2026-12-21. Authorises %s with SHA-256 %s."
        % (m.PREREG_DOC.name, m._prereg_sha256()),
        encoding="utf-8")
    monkeypatch.setattr(m, "GRANT_DOC", doc)
    return doc


def _arm_result(arm: str, ll110: float, ll200: float) -> dict:
    if arm == "no_removal_normal":
        before, post, final = 10, 10, 10
        removed = 0
        durable = None
        remove_tag = None
        callback_count = 10
        masked = False
        ingested, skipped = 20, 0
        total_observe = 1600
    elif arm == "removal_normal":
        before, post, final = 10, 0, 5
        removed = 10
        durable = False
        remove_tag = "target"
        callback_count = 5
        masked = False
        ingested, skipped = 20, 0
        total_observe = 1600
    elif arm == "no_removal_masked":
        before, post, final = 10, 10, 10
        removed = 0
        durable = None
        remove_tag = None
        callback_count = 10
        masked = True
        ingested, skipped = 0, 20
        total_observe = 1580
    else:
        before, post, final = 10, 0, 2
        removed = 10
        durable = False
        remove_tag = "target"
        callback_count = 2
        masked = True
        ingested, skipped = 0, 20
        total_observe = 1580

    tracked = [
        {"sleep_cycle": cycle, "count": callback_count}
        for cycle in range(m.REMOVAL_CYCLE + 1, m.FULL_CYCLES + 1)
    ]
    baseline = {
        "family": "bigram",
        "config": {"alpha": 0.5, "half_life": None, "window": None},
        "tuning_log_loss": 1.4,
        "log_loss": 1.4,
        "brier": 0.2,
        "n": 100,
    }
    return {
        "ok": True,
        "database": "synthetic",
        "arm": arm,
        "remove_tag": remove_tag,
        "durable": durable,
        "masked_continuation": masked,
        "edges_removed": removed,
        "edge_counts": {
            "before": before,
            "post_removal": post,
            "final": final,
        },
        "target_outgoing_after_each_sleep_cycle": tracked,
        "target_outgoing_by_destination": {
            "held_flip_p": {
                "cycle_110_before_removal": 4,
                "cycle_110_post_removal": 0 if removed else 4,
                "cycle_200": 0 if arm == "removal_normal" else 1,
            },
            "all_other_tags": {
                "cycle_110_before_removal": 6,
                "cycle_110_post_removal": 0 if removed else 6,
                "cycle_200": 2,
            },
        },
        "masking": {
            "masked_continuation": masked,
            "continuation_held_flip_p_events": 20,
            "trainable_held_flip_p_events": 20,
            "ingested_held_flip_p_events": ingested,
            "skipped_held_flip_p_events": skipped,
        },
        "tombstone_rows": {"post_removal": 0, "final": 0},
        "rows": {
            "formation_observe_env": 800,
            "observe_env": total_observe,
            "events_total": total_observe,
        },
        "transfer_cycle_110": {
            "organica": {"log_loss": ll110, "brier": 0.2, "n": 100},
            "baseline": baseline,
            "margin_baseline_minus_organica": round(1.4 - ll110, 6),
        },
        "transfer_cycle_200": {
            "organica": {"log_loss": ll200, "brier": 0.2, "n": 100},
            "baseline": baseline,
            "margin_baseline_minus_organica": round(1.4 - ll200, 6),
        },
        "bigram_baseline_transfer": baseline,
        "memory_class": m.EXPECTED_MEMORY_CLASS,
        "sleep_class": m.EXPECTED_SLEEP_CLASS,
        "primary_cycle": m.PRIMARY_CYCLE,
        "endpoint": m.ENDPOINT,
        "residual_state": m.RESIDUAL_STATE,
    }


def _primary_parts() -> dict[tuple[int, str, bool], dict]:
    parts: dict[tuple[int, str, bool], dict] = {}
    for index, seed in enumerate(m.PRIMARY_SEEDS):
        target = "target%s" % seed
        world_digest = hashlib.sha256(
            ("world-%s" % seed).encode("utf-8")).hexdigest()
        world_config = {
            "seed": seed, "cycles": 200, "events_per_cycle": 8,
            "regime_cycles": 200, "held_cell_index": index,
        }
        primary_pid = 10000 + seed
        replicate_pid = 900000 + seed
        for replicate in (False, True):
            if replicate and seed != m.REPLICATE_SEED:
                continue
            pid = replicate_pid if replicate else primary_pid
            for arm in m.ARMS:
                no_110 = round(1.000 + 0.001 * index, 6)
                no_200 = round(1.500 + 0.001 * index, 6)
                removal_110 = round(1.010 + 0.002 * index, 6)
                removal_normal_200 = round(1.503 + 0.001 * index, 6)
                removal_masked_200 = round(1.530 + 0.001 * index, 6)
                no_masked_200 = round(1.505 + 0.001 * index, 6)
                if arm == "no_removal_normal":
                    ll110, ll200 = no_110, no_200
                elif arm == "removal_normal":
                    ll110, ll200 = removal_110, removal_normal_200
                elif arm == "no_removal_masked":
                    ll110, ll200 = no_110, no_masked_200
                else:
                    ll110, ll200 = removal_110, removal_masked_200
                result = _arm_result(arm, ll110, ll200)
                if arm in m.REMOVAL_ARMS:
                    result["remove_tag"] = target
                part = {
                    "kind": m.PART_KIND,
                    "seed": seed,
                    "arm": arm,
                    "replicate": replicate,
                    "cycles": m.FULL_CYCLES,
                    "target_tag": target,
                    "target_cell": "p0q1",
                    "held_cell": "p0q1",
                    "held_cell_flip_p": "p1q1",
                    "held_flip_tags": ["f0", "f1"],
                    "world_digest": world_digest,
                    "world_config": world_config,
                    "vocabulary_size": 8,
                    "vocabulary_sha256": "a" * 64,
                    "prereg_sha256": m._prereg_sha256(),
                    "harness_sha256": m._harness_sha256(),
                    "process_id": pid,
                    "run_id": "%s-%s-%s" % (seed, arm, replicate),
                    "arm_result": result,
                    "runner": m.EXPECTED_RUNNER,
                }
                parts[(seed, arm, replicate)] = engine_stamp.stamp(part)
    return parts


def _write_parts(primary_parts: dict[tuple[int, str, bool], dict]) -> None:
    if primary_parts:
        m.PARTS_DIR.mkdir(parents=True, exist_ok=True)
    for (seed, arm, replicate), part in primary_parts.items():
        suffix = "__replicate" if replicate else ""
        (m.PARTS_DIR / ("seed_%s__%s%s.json" % (seed, arm, suffix))).write_text(
            json.dumps(part, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")


def _write_artifact(artifact: dict) -> None:
    record = m._write_artifact(artifact)
    m.render_page(record)


def _setup_block(tmp_path: Path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "PARTS_DIR", tmp_path / "parts")
    monkeypatch.setattr(m, "ARTIFACT", tmp_path / "artifact.json")
    monkeypatch.setattr(m, "PAGE", tmp_path / "page.md")
    monkeypatch.setattr(m.engine_stamp, "runner", lambda: m.EXPECTED_RUNNER)
    primary = _primary_parts()
    _write_parts(primary)
    artifact = m.evaluate_block(primary)
    _write_artifact(artifact)
    return artifact, primary


# ---------------------------------------------------------------------------
# Protocol constants and pure functions
# ---------------------------------------------------------------------------

def test_protocol_constants():
    assert m.PRIMARY_SEEDS == (20510001, 20510002, 20510003, 20510004, 20510005)
    assert m.REPLICATE_SEED == 20510001
    assert m.BOOTSTRAP_SEED == 20510006
    assert m.ARMS == (
        "no_removal_normal", "removal_normal",
        "no_removal_masked", "removal_masked")
    assert m.FULL_CYCLES == 200
    assert m.REMOVAL_CYCLE == 110
    assert m.PRIMARY_CYCLE == 200
    assert m.ENDPOINT == (
        "late_transfer_split_log_loss_difference_in_differences_cycle_200")
    assert m.EXPECTED_ENGINE_VERSION == "0.18.0"


def test_contrast_and_block_label_boundaries():
    assert m._contrast_class(0.01, 0.02, 1e-6) == "MASKING_INCREASES_EFFECT"
    assert m._contrast_class(-0.02, -0.01, 1e-6) == "MASKING_REDUCES_EFFECT"
    assert m._contrast_class(-1e-6, 1e-6, 1e-6) == "NO_DIFFERENCE"
    assert m._contrast_class(-0.01, 0.05, 1e-6) == "UNRESOLVED"

    failing = {"G1": {"pass": False}}
    assert m._block_label(failing, "MASKING_INCREASES_EFFECT") == "VOID"
    passing = {"G1": {"pass": True}}
    assert m._block_label(passing, "MASKING_INCREASES_EFFECT") == (
        "NEW_EVIDENCE_REQUIRED")
    assert m._block_label(passing, "MASKING_REDUCES_EFFECT") == (
        "NEW_EVIDENCE_OPPOSED")
    assert m._block_label(passing, "NO_DIFFERENCE") == (
        "ORDINARY_REPETITION_SUFFICIENT")
    assert m._block_label(passing, "UNRESOLVED") == "INCONCLUSIVE"
    assert m._block_label(passing, None) == "VOID"


def test_world_digest_includes_events_config_and_held_cell():
    base = {
        "events": ["alpha beta"],
        "config": {"seed": 1},
        "held_cell": "p0q1",
    }
    first = m._world_digest(base)
    assert first == m._world_digest(copy.deepcopy(base))
    changed = copy.deepcopy(base)
    changed["held_cell"] = "p1q0"
    assert m._world_digest(changed) != first
    changed = copy.deepcopy(base)
    changed["config"]["seed"] = 2
    assert m._world_digest(changed) != first
    changed = copy.deepcopy(base)
    changed["events"] = ["alpha gamma"]
    assert m._world_digest(changed) != first


def test_held_flip_p_masking_rule():
    world = {
        "cells": ["p0q1", "p1q1", "p0q1", "p1q1", "p2q2"],
        "held_cell": "p0q1",
        "held_cell_flip_p": "p1q1",
    }
    assert m._is_held_flip_p_event(world, 1) is True
    assert m._is_held_flip_p_event(world, 2) is False
    assert m._is_held_flip_p_event(world, 3) is True
    assert m._is_held_flip_p_event(world, 4) is False
    assert m._is_held_flip_p_event(world, 0) is False


# ---------------------------------------------------------------------------
# Synthetic block evaluation and check
# ---------------------------------------------------------------------------

def test_valid_synthetic_block_passes_all_gates_and_check(tmp_path, monkeypatch):
    artifact, _ = _setup_block(tmp_path, monkeypatch)
    assert artifact["status"] == "RUN"
    assert set(artifact["gates"]) == {
        "G1_shipped_build_identity",
        "G2_removal_fired",
        "G3_same_world_and_pre_continuation",
        "G4_masking_fired",
        "G5_initial_effect_present",
        "G6_normal_regeneration_live",
        "G7_floor_measurable",
        "G8_endpoint_is_the_claim",
        "G9_seed_axis_live",
    }
    assert all(gate["pass"] for gate in artifact["gates"].values())
    assert artifact["contrast_class"] == "MASKING_INCREASES_EFFECT"
    assert artifact["block_label"] == "NEW_EVIDENCE_REQUIRED"
    assert artifact["floor"] == 1e-6
    assert artifact["primary_cycle"] == 200
    assert artifact["endpoint"] == m.ENDPOINT
    assert m.check() == []


def test_primary_contrast_is_masked_minus_normal_removal_effect(
        tmp_path, monkeypatch):
    artifact, _ = _setup_block(tmp_path, monkeypatch)
    assert artifact["contrast_p"]["values"] == [0.022] * 5
    assert artifact["contrast_p"]["mean"] == 0.022


def test_gate_failure_makes_block_void(tmp_path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    parts = _primary_parts()
    parts[(m.PRIMARY_SEEDS[0], "removal_normal", False)][
        "arm_result"]["edge_counts"]["final"] = 0
    artifact = m.evaluate_block(parts)
    assert artifact["gates"]["G6_normal_regeneration_live"]["pass"] is False
    assert artifact["block_label"] == "VOID"
    assert artifact["contrast_class"] is None


def test_bad_masking_fails_g4_and_voids_block(tmp_path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    parts = _primary_parts()
    result = parts[(m.PRIMARY_SEEDS[0], "removal_masked", False)][
        "arm_result"]
    result["masking"]["skipped_held_flip_p_events"] = 19
    artifact = m.evaluate_block(parts)
    assert artifact["gates"]["G4_masking_fired"]["pass"] is False
    assert artifact["block_label"] == "VOID"


def test_wrong_c110_masked_ll_fails_g3(tmp_path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    parts = _primary_parts()
    parts[(m.PRIMARY_SEEDS[0], "removal_masked", False)][
        "arm_result"]["transfer_cycle_110"]["organica"]["log_loss"] = 1.5
    artifact = m.evaluate_block(parts)
    assert artifact["gates"]["G3_same_world_and_pre_continuation"]["pass"] is False
    assert artifact["block_label"] == "VOID"


def test_same_process_replicate_fails_g7_and_voids_block(tmp_path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    parts = _primary_parts()
    primary_pid = parts[(m.REPLICATE_SEED, "removal_normal", False)][
        "process_id"]
    for arm in m.ARMS:
        parts[(m.REPLICATE_SEED, arm, True)]["process_id"] = primary_pid
    artifact = m.evaluate_block(parts)
    assert artifact["gates"]["G7_floor_measurable"]["pass"] is False
    assert artifact["block_label"] == "VOID"


def test_check_without_grant_reports_failure_and_blocks_cells(
        tmp_path, monkeypatch, capsys):
    _setup_block(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "GRANT_DOC", tmp_path / "missing-grant.md")
    problems = m.check()
    assert any("grant" in problem for problem in problems)
    assert m.main(["--check"]) == 1
    out = capsys.readouterr().out
    assert "FAILED" in out and "grant" in out

    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0])]) == 2
    err = capsys.readouterr().err
    assert "BLOCKED" in err and "grant" in err


def test_grant_must_name_prereg_and_sha(tmp_path, monkeypatch):
    doc = tmp_path / "grant.md"
    doc.write_text("Dated 2026-12-21. Granted.", encoding="utf-8")
    monkeypatch.setattr(m, "GRANT_DOC", doc)
    assert m._grant_present() is False
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0])]) == 2
    doc.write_text("Names %s but no hash." % m.PREREG_DOC.name,
                   encoding="utf-8")
    assert m._grant_present() is False
    doc.write_text("%s %s" % (m.PREREG_DOC.name, m._prereg_sha256()),
                   encoding="utf-8")
    assert m._grant_present() is True


def test_measure_refuses_off_protocol_seed_replicate_or_cycles(
        tmp_path, monkeypatch, capsys):
    _grant_file(tmp_path, monkeypatch)
    assert m.main(["--measure", "--seed", "20261100"]) == 2
    err = capsys.readouterr().err
    assert "not a regeneration-source primary seed" in err
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[1]),
                   "--replicate"]) == 2
    err = capsys.readouterr().err
    assert "replicate seed" in err
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0]),
                   "--cycles", "40"]) == 2
    err = capsys.readouterr().err
    assert "fixes cycles at 200" in err


def test_writers_record_canonical_runner_and_harness_sha(tmp_path, monkeypatch):
    artifact, _ = _setup_block(tmp_path, monkeypatch)
    monkeypatch.setattr(m.engine_stamp, "runner", lambda: "__main__")
    artifact["runner"] = "__main__"
    record = m._write_artifact(artifact)
    assert record["runner"] == m.EXPECTED_RUNNER
    assert record["harness_sha256"] == m._harness_sha256()

    seed_data = {
        "seed": m.PRIMARY_SEEDS[0],
        "replicate": False,
        "cycles": m.FULL_CYCLES,
        "target_tag": "target",
        "target_cell": "p0q1",
        "held_cell": "p0q1",
        "held_cell_flip_p": "p1q1",
        "held_flip_tags": ["f0"],
        "world_digest": "a" * 64,
        "world_config": {"seed": m.PRIMARY_SEEDS[0]},
        "vocabulary_size": 8,
        "vocabulary_sha256": "b" * 64,
        "prereg_sha256": m._prereg_sha256(),
        "process_id": 1,
        "run_id": "synthetic",
        "arms": {
            "no_removal_normal": _arm_result(
                "no_removal_normal", 1.0, 1.1),
        },
    }
    part_path = m._write_primary_part(seed_data, "no_removal_normal")
    part = json.loads(part_path.read_text(encoding="utf-8"))
    assert part["runner"] == m.EXPECTED_RUNNER
    assert part["harness_sha256"] == m._harness_sha256()


def test_check_refuses_changed_harness_sha_in_artifact_and_part(
        tmp_path, monkeypatch):
    artifact, _ = _setup_block(tmp_path, monkeypatch)
    artifact["harness_sha256"] = "0" * 64
    _write_artifact(artifact)
    problems = m.check()
    assert any("artifact harness_sha256" in problem for problem in problems)

    artifact, _ = _setup_block(tmp_path, monkeypatch)
    path = m.PARTS_DIR / (
        "seed_%s__removal_normal.json" % m.PRIMARY_SEEDS[0])
    part = json.loads(path.read_text(encoding="utf-8"))
    part["harness_sha256"] = "0" * 64
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("harness_sha256" in problem and "removal_normal" in problem
               for problem in problems)


def test_check_refuses_changed_preregistration_and_page_mismatch(
        tmp_path, monkeypatch):
    artifact, _ = _setup_block(tmp_path, monkeypatch)
    artifact["prereg_sha256"] = "0" * 64
    _write_artifact(artifact)
    problems = m.check()
    assert any("prereg_sha256" in problem for problem in problems)

    artifact, _ = _setup_block(tmp_path, monkeypatch)
    m.PAGE.write_text("hand-edited page\n", encoding="utf-8")
    problems = m.check()
    assert any("page does not match the rendered artifact" in problem
               for problem in problems)


def test_check_refuses_missing_part_and_part_tamper(tmp_path, monkeypatch):
    artifact, primary = _setup_block(tmp_path, monkeypatch)
    path = m.PARTS_DIR / (
        "seed_%s__removal_masked.json" % m.PRIMARY_SEEDS[0])
    saved = path.read_text(encoding="utf-8")
    path.unlink()
    problems = m.check()
    assert any("missing primary part seed %s arm removal_masked"
               % m.PRIMARY_SEEDS[0] in problem for problem in problems)
    path.write_text(saved, encoding="utf-8")

    part = json.loads(path.read_text(encoding="utf-8"))
    part["prereg_sha256"] = "0" * 64
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("prereg_sha256" in problem and "removal_masked" in problem
               for problem in problems)

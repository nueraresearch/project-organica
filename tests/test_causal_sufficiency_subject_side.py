"""Tests for benchmarks/causal_sufficiency_subject_side.py and its grant gate.

LAYER = "synthetic"
"""

from __future__ import annotations

LAYER = "synthetic"

import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from benchmarks import causal_sufficiency_subject_side as m  # noqa: E402
from benchmarks.acquisition_compositional import generate_compositional_world  # noqa: E402


def test_grant_gate_refuses_without_document(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, "GRANT_DOC", tmp_path / "missing-grant.md")
    assert m._grant_present() is False
    # REFUSED path: the grant gate must stop before any cell runs.
    assert m.main(["--measure", "--seed", "20261100", "--cycles", "1"]) == 2
    err = capsys.readouterr().err
    assert "BLOCKED" in err
    assert "dated grant" in err


def test_check_mode_reports_missing_grant(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, "GRANT_DOC", tmp_path / "missing-grant.md")
    assert m.main(["--check"]) == 1
    out = capsys.readouterr().out
    assert "FAILED" in out
    assert "missing grant document" in out


def test_grant_gate_opens_with_document(tmp_path, monkeypatch):
    doc = tmp_path / "grant.md"
    doc.write_text("granted", encoding="utf-8")
    monkeypatch.setattr(m, "GRANT_DOC", doc)
    assert m._grant_present() is True


def test_target_and_sham_are_chosen_by_world_metadata():
    world = generate_compositional_world(seed=20261100, cycles=40)
    target, sham, held_cell, opp_cell = m._target_and_sham(world)
    held_tags = sorted(world["held_cell_tags"])
    assert target == held_tags[0]
    assert world["tag_to_cell"][target] == held_cell
    assert sham == sorted(world["cell_tags"][opp_cell])[0]
    assert target != sham
    assert world["tag_to_cell"][target] != world["tag_to_cell"][sham]


def test_time_course_classification_boundaries():
    assert m._time_course_class(0.002, 0.0005) == "REGENERATED"
    assert m._time_course_class(0.002, 0.001) == "PERSISTENT_EFFECT"
    assert m._time_course_class(0.002, -0.5) == "PERSISTENT_EFFECT"
    assert m._time_course_class(0.0, 0.0) == "NO_INITIAL_EFFECT"
    assert m._time_course_class(-0.001, 0.0) == "NO_INITIAL_EFFECT"
    assert m._time_course_class(None, None) == "NO_INITIAL_EFFECT"


def test_contrast_class_boundaries():
    assert m._contrast_class(0.01, 0.02, 1e-6) == "CAUSALLY_SUFFICIENT"
    assert m._contrast_class(-0.02, -0.01, 1e-6) == "SHAM_LARGER"
    assert m._contrast_class(-1e-6, 1e-6, 1e-6) == "NOT_SUFFICIENT"
    assert m._contrast_class(-0.01, 0.05, 1e-6) == "UNRESOLVED"


def test_bootstrap_ci_is_deterministic_and_brackets_mean():
    values = [0.1, 0.2, 0.3, 0.4, 0.5]
    first = m._bootstrap_ci(values, replicates=2000, seed=20261217)
    second = m._bootstrap_ci(values, replicates=2000, seed=20261217)
    assert first == second
    assert first["lo"] <= first["mean"] <= first["hi"]
    assert first["n_values"] == 5


def test_block_label_is_void_when_any_gate_fails():
    gates = {
        "G1": {"pass": True},
        "G2": {"pass": False},
    }
    assert m._block_label(gates, "CAUSALLY_SUFFICIENT") == "VOID"
    passing = {"G1": {"pass": True}}
    assert m._block_label(passing, "CAUSALLY_SUFFICIENT") == "SUBJECT_SIDE_SUFFICIENT"
    assert m._block_label(passing, "SHAM_LARGER") == "SUBJECT_SIDE_NOT_SUFFICIENT"
    assert m._block_label(passing, "NOT_SUFFICIENT") == "SUBJECT_SIDE_INERT"
    assert m._block_label(passing, "UNRESOLVED") == "INCONCLUSIVE"


def test_run_seed_smoke_produces_expected_fields():
    result = m.run_seed(seed=20261100, cycles=40)
    assert result["ok"] is True
    assert set(result["arms"]) == set(m.ARMS)
    assert result["target_tag"] != result["sham_tag"]
    for arm in m.ARMS:
        arm_result = result["arms"][arm]
        assert arm_result["endpoint"] == m.ENDPOINT
        assert arm_result["residual_state"] == m.RESIDUAL_STATE
        assert arm_result["rows"]["observe_env"] > 0
        assert "edge_counts" in arm_result


def test_completed_block_parts_and_artifact_check():
    assert m.ARTIFACT.exists(), "results artifact missing"
    artifact = json.loads(m.ARTIFACT.read_text(encoding="utf-8"))
    assert artifact["status"] == "RUN"
    assert artifact["seeds"] == list(m.PRIMARY_SEEDS)
    assert artifact["arms"] == list(m.ARMS)
    assert artifact["cycles"] == m.FULL_CYCLES
    assert set(artifact["gates"]) == {
        "G1_intervention_fired", "G2_single_variable",
        "G3_target_sham_distinct", "G4_seeds_live",
        "G5_floor_measurable", "G6_endpoint_is_the_claim",
        "G7_residual_state_named",
    }
    assert artifact["prereg_sha256"] == hashlib.sha256(
        m.PREREG_DOC.read_bytes()).hexdigest()
    assert artifact["block_label"] in {
        "VOID", "SUBJECT_SIDE_SUFFICIENT", "SUBJECT_SIDE_NOT_SUFFICIENT",
        "SUBJECT_SIDE_INERT", "INCONCLUSIVE",
    }
    assert m.check() == []


def test_evaluate_block_treats_missing_delta_as_not_varies_and_renders():
    parts = copy.deepcopy(m._load_parts())
    for (seed, arm, replicate), part in parts.items():
        if not replicate:
            part["arm_result"]["live_beliefs"] = 1
            part["arm_result"]["live_theories"] = 1
    parts[(m.PRIMARY_SEEDS[0], "intervention", False)]["arm_result"][
        "transfer"]["organica"]["log_loss"] = None
    parts[(m.PRIMARY_SEEDS[1], "intervention", False)]["arm_result"][
        "transfer"]["organica"]["log_loss"] = 0.45
    evaluated = m.evaluate_block(parts, cycles=m.FULL_CYCLES)
    assert evaluated["gates"]["G4_seeds_live"]["varies"] is False
    assert evaluated["gates"]["G4_seeds_live"]["pass"] is False
    assert evaluated["gates"]["G6_endpoint_is_the_claim"]["pass"] is False
    assert evaluated["block_label"] == "VOID"
    assert evaluated["contrast_c"]["replicates"] == m.BOOTSTRAP_REPLICATES
    assert evaluated["contrast_c"]["seed"] == m.BOOTSTRAP_SEED
    assert evaluated["time_course"]["late_mean_causal_delta"] is None
    page = m._render_page(evaluated)
    assert "C values:" in page


def test_evaluate_block_rejects_part_cycles_mismatch():
    parts = copy.deepcopy(m._load_parts())
    parts[(m.PRIMARY_SEEDS[0], "control", False)]["cycles"] = 40
    with pytest.raises(ValueError, match="cycles"):
        m.evaluate_block(parts, cycles=m.FULL_CYCLES)


def test_check_detects_part_prereg_tamper(tmp_path, monkeypatch):
    parts_dir = tmp_path / "parts"
    shutil.copytree(m.PARTS_DIR, parts_dir)
    artifact = tmp_path / "artifact.json"
    shutil.copy2(m.ARTIFACT, artifact)
    page = tmp_path / "page.md"
    shutil.copy2(m.PAGE, page)
    monkeypatch.setattr(m, "PARTS_DIR", parts_dir)
    monkeypatch.setattr(m, "ARTIFACT", artifact)
    monkeypatch.setattr(m, "PAGE", page)
    assert m.check() == []
    part_path = parts_dir / "seed_20261100__control.json"
    part = json.loads(part_path.read_text(encoding="utf-8"))
    part["prereg_sha256"] = "0" * 64
    part_path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    problems = m.check()
    assert any("prereg_sha256" in problem and "part" in problem
               for problem in problems)


def test_intervention_readback_zero_in_all_primary_seeds():
    parts = m._load_parts()
    for seed in m.PRIMARY_SEEDS:
        for arm in m.ARMS:
            assert (seed, arm, False) in parts, (seed, arm)
        control = parts[(seed, "control", False)]["arm_result"]
        intervention = parts[(seed, "intervention", False)]["arm_result"]
        sham = parts[(seed, "sham", False)]["arm_result"]
        assert (control["edge_counts"]["target"]["before"]
                == control["edge_counts"]["target"]["post_removal"])
        assert intervention["edge_counts"]["target"]["post_removal"] == 0
        assert intervention["edge_counts"]["target"]["before"] > 0
        assert sham["edge_counts"]["sham"]["post_removal"] == 0
        assert sham["edge_counts"]["sham"]["before"] > 0

"""Tests for benchmarks/causal_sufficiency_subject_side_v2.py.

The tests use synthetic parts only.  No qualification or primary cell runs.
LAYER = "synthetic"
"""

from __future__ import annotations

LAYER = "synthetic"

import copy
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from benchmarks import causal_sufficiency_subject_side_v2 as m  # noqa: E402


# ---------------------------------------------------------------------------
# Synthetic fixtures
# ---------------------------------------------------------------------------

def _grant_file(tmp_path: Path, monkeypatch) -> Path:
    doc = tmp_path / "grant-v2.md"
    doc.write_text(
        "Dated 2026-12-18. Authorises %s with SHA-256 %s."
        % (m.PREREG_DOC.name, m._prereg_sha256()),
        encoding="utf-8")
    monkeypatch.setattr(m, "GRANT_DOC", doc)
    return doc


def _qual_part(seed: int, rotation: int, beliefs110: int = 3,
               theories110: int = 2, beliefs200: int = 3,
               theories200: int = 2, cycles: int = m.FULL_CYCLES) -> dict:
    part = {
        "kind": "causal_sufficiency_subject_side_v2_qualification",
        "seed": seed,
        "rotation": rotation,
        "cycles": cycles,
        "stimulus_design": m.QUALIFICATION_DESIGN,
        "stimulus_events": m.QUALIFICATION_EVENTS,
        "events_per_cycle": 8,
        "bootstrap_store": True,
        "prereg_sha256": m._prereg_sha256(),
        "live_beliefs_cycle_110": beliefs110,
        "live_theories_cycle_110": theories110,
        "live_beliefs_cycle_200": beliefs200,
        "live_theories_cycle_200": theories200,
    }
    part["pass"] = m._qualification_seed_pass(part)
    return part


def _qual_parts() -> dict[int, dict]:
    return {
        seed: _qual_part(seed, index)
        for index, seed in enumerate(m.QUALIFICATION_SEEDS)
    }


def _arm_result(arm: str, ll110: float, late_ll: float,
                target_before: int = 15, sham_before: int = 15,
                obs: int = 100, total: int = 130,
                beliefs110: int = 5, theories110: int = 0,
                beliefs200: int = 5, theories200: int = 0) -> dict:
    if arm == "control":
        counts = {
            "target": {"before": target_before,
                       "post_removal": target_before,
                       "final": target_before},
            "sham": {"before": sham_before,
                     "post_removal": sham_before,
                     "final": sham_before},
        }
        removed = 0
        remove_tag = None
    elif arm == "intervention":
        counts = {
            "target": {"before": target_before, "post_removal": 0,
                       "final": target_before},
            "sham": {"before": sham_before,
                     "post_removal": sham_before,
                     "final": sham_before},
        }
        removed = target_before
        remove_tag = "target"
    else:
        counts = {
            "target": {"before": target_before,
                       "post_removal": target_before,
                       "final": target_before},
            "sham": {"before": sham_before, "post_removal": 0,
                     "final": sham_before},
        }
        removed = sham_before
        remove_tag = "sham"
    return {
        "ok": True,
        "database": "synthetic",
        "remove_tag": remove_tag,
        "edges_removed": removed,
        "edge_counts": counts,
        "rows": {"observe_env": obs, "events_total": total},
        "primary_transfer": {
            "organica": {"log_loss": ll110},
            "baseline": {"log_loss": None},
            "margin_baseline_minus_organica": None,
        },
        "transfer": {
            "organica": {"log_loss": late_ll},
            "baseline": {"log_loss": None},
            "margin_baseline_minus_organica": None,
        },
        "live_beliefs_cycle_110": beliefs110,
        "live_theories_cycle_110": theories110,
        "live_beliefs_cycle_200": beliefs200,
        "live_theories_cycle_200": theories200,
        "last_cycle": 199,
        "primary_cycle": m.PRIMARY_CYCLE,
        "endpoint": m.ENDPOINT,
        "residual_state": m.RESIDUAL_STATE,
    }


def _primary_parts(qualification_digest: str | None = None
                   ) -> dict[tuple[int, str, bool], dict]:
    if qualification_digest is None:
        qualification_digest = m._qualification_digest(
            m.evaluate_qualification(_qual_parts()))
    parts: dict[tuple[int, str, bool], dict] = {}
    for index, seed in enumerate(m.PRIMARY_SEEDS):
        target = "target%s" % seed
        sham = "sham%s" % seed
        control_ll = 1.0 + 0.001 * index
        late_control = control_ll + 0.5
        for arm in m.ARMS:
            if arm == "control":
                ll = control_ll
                late = late_control
            elif arm == "intervention":
                ll = control_ll + 0.010 + 0.001 * index
                # Late effect shrinks: time course should be REGENERATED.
                late = late_control + 0.001 + 0.0001 * index
            else:
                ll = control_ll + 0.002
                late = late_control + 0.001
            for replicate in (False, True):
                if replicate and seed != m.REPLICATE_SEED:
                    continue
                result = _arm_result(arm, ll, late)
                result["remove_tag"] = (
                    target if arm == "intervention"
                    else sham if arm == "sham" else None)
                parts[(seed, arm, replicate)] = {
                    "kind": "causal_sufficiency_subject_side_v2_primary_cell",
                    "seed": seed,
                    "arm": arm,
                    "replicate": replicate,
                    "cycles": m.FULL_CYCLES,
                    "target_tag": target,
                    "sham_tag": sham,
                    "target_cell": "p0q1",
                    "sham_cell": "p1q0",
                    "held_cell": "p0q1",
                    "opposite_cell": "p1q0",
                    "prereg_sha256": m._prereg_sha256(),
                    "qualification_passed": True,
                    "qualification_digest": qualification_digest,
                    "arm_result": result,
                }
    return parts


def _write_parts(qual_parts: dict[int, dict],
                 primary_parts: dict[tuple[int, str, bool], dict]) -> None:
    if qual_parts:
        m.QUALIFICATION_DIR.mkdir(parents=True, exist_ok=True)
    if primary_parts:
        m.PRIMARY_DIR.mkdir(parents=True, exist_ok=True)
    for seed, part in qual_parts.items():
        (m.QUALIFICATION_DIR / ("seed_%s.json" % seed)).write_text(
            json.dumps(part, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
    for (seed, arm, replicate), part in primary_parts.items():
        suffix = "__replicate" if replicate else ""
        (m.PRIMARY_DIR / ("seed_%s__%s%s.json" % (seed, arm, suffix))).write_text(
            json.dumps(part, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")


def _write_artifact(artifact: dict) -> None:
    m.ARTIFACT.write_text(
        json.dumps(artifact, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    m.render_page(artifact)


def _setup_block(tmp_path: Path, monkeypatch,
                 qual_parts: dict[int, dict] | None = None,
                 primary_parts: dict[tuple[int, str, bool], dict] | None = None):
    _grant_file(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "QUALIFICATION_DIR",
                        tmp_path / "parts" / "qualification")
    monkeypatch.setattr(m, "PRIMARY_DIR", tmp_path / "parts" / "primary")
    monkeypatch.setattr(m, "ARTIFACT", tmp_path / "artifact.json")
    monkeypatch.setattr(m, "PAGE", tmp_path / "page.md")
    qual = _qual_parts() if qual_parts is None else qual_parts
    if primary_parts is None:
        digest = (m._qualification_digest(m.evaluate_qualification(qual))
                  if all(seed in qual for seed in m.QUALIFICATION_SEEDS)
                  else None)
        primary = _primary_parts(digest)
    else:
        primary = primary_parts
    _write_parts(qual, primary)
    artifact = m.evaluate_block(qual, primary)
    _write_artifact(artifact)
    return artifact, qual, primary


# ---------------------------------------------------------------------------
# Pure functions and protocol constants
# ---------------------------------------------------------------------------

def test_v2_protocol_constants_and_qualification_stream():
    assert m.PRIMARY_SEEDS == (20350101, 20350102, 20350103, 20350104, 20350105)
    assert m.QUALIFICATION_SEEDS == (
        20350106, 20350107, 20350108, 20350109, 20350110)
    assert m.ARMS == ("control", "intervention", "sham")
    assert m.FULL_CYCLES == 200
    assert m.REMOVAL_CYCLE == 110
    assert m.PRIMARY_CYCLE == 110
    assert m.REPLICATE_SEED == 20350101
    assert m.QUALIFICATION_DESIGN == "L1_hub1_t3_disjoint"
    assert m.QUALIFICATION_EVENTS == 216
    events = m.qualification_stream()
    assert len(events) == 216
    assert m.rotated(events, 0) == events
    assert m.rotated(events, 1) == events[1:] + events[:1]


def test_qualification_seed_pass_requires_belief_and_theory_both_cycles():
    base = _qual_part(20350106, 0)
    assert m._qualification_seed_pass(base) is True
    for field in (
        "live_beliefs_cycle_110", "live_theories_cycle_110",
        "live_beliefs_cycle_200", "live_theories_cycle_200",
    ):
        broken = dict(base)
        broken[field] = 0
        assert m._qualification_seed_pass(broken) is False
    missing = dict(base)
    missing["live_theories_cycle_110"] = None
    assert m._qualification_seed_pass(missing) is False


def test_evaluate_qualification_passes_and_fails_honestly():
    parts = _qual_parts()
    summary = m.evaluate_qualification(parts)
    assert summary["passed"] is True
    assert summary["missing_seeds"] == []
    assert len(summary["rows"]) == 5

    failed = copy.deepcopy(parts)
    failed[m.QUALIFICATION_SEEDS[2]]["live_theories_cycle_200"] = 0
    summary_failed = m.evaluate_qualification(failed)
    assert summary_failed["passed"] is False
    assert summary_failed["rows"][2]["pass"] is False

    missing = copy.deepcopy(parts)
    missing.pop(m.QUALIFICATION_SEEDS[4])
    summary_missing = m.evaluate_qualification(missing)
    assert summary_missing["passed"] is False
    assert summary_missing["missing_seeds"] == [m.QUALIFICATION_SEEDS[4]]


def test_qualification_rotation_and_cycles_are_validated():
    parts = _qual_parts()
    parts[m.QUALIFICATION_SEEDS[0]]["rotation"] = 3
    with pytest.raises(ValueError, match="rotation"):
        m.evaluate_qualification(parts)
    parts = _qual_parts()
    parts[m.QUALIFICATION_SEEDS[0]]["cycles"] = 40
    with pytest.raises(ValueError, match="cycles"):
        m.evaluate_qualification(parts)


def test_failed_g0_stops_before_primary_cells():
    qual = _qual_parts()
    qual[m.QUALIFICATION_SEEDS[0]]["live_theories_cycle_110"] = 0
    artifact = m.evaluate_block(qual, {})
    assert artifact["status"] == "QUALIFICATION_FAILED"
    assert artifact["block_label"] is None
    assert set(artifact["gates"]) == {"G0_qualification_theory_layer_live"}
    assert artifact["gates"]["G0_qualification_theory_layer_live"]["pass"] is False
    assert "no primary cell" in artifact["message"].lower()
    page = m._render_page(artifact)
    assert "No primary cell ran" in page
    assert "Block label:** none" in page

    with pytest.raises(ValueError, match="qualification did not pass"):
        m.evaluate_block(qual, _primary_parts())


def test_passed_g0_finishes_without_primary_cells(tmp_path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "QUALIFICATION_DIR",
                        tmp_path / "parts" / "qualification")
    monkeypatch.setattr(m, "PRIMARY_DIR", tmp_path / "parts" / "primary")
    monkeypatch.setattr(m, "ARTIFACT", tmp_path / "artifact.json")
    monkeypatch.setattr(m, "PAGE", tmp_path / "page.md")
    qual = _qual_parts()
    _write_parts(qual, {})
    artifact = m.evaluate_block(qual, {})
    assert artifact["status"] == "QUALIFICATION_PASSED"
    assert artifact["block_label"] is None
    assert set(artifact["gates"]) == {"G0_qualification_theory_layer_live"}
    assert artifact["gates"]["G0_qualification_theory_layer_live"]["pass"] is True
    _write_artifact(artifact)
    assert m.check() == []
    page = m.PAGE.read_text(encoding="utf-8")
    assert "QUALIFICATION_PASSED" in page
    assert "G0 passed. No primary cell ran." in page
    assert not m.PRIMARY_DIR.exists()

    _write_parts({}, _primary_parts(artifact["qualification_digest"]))
    problems = m.check()
    assert any("primary parts present despite qualification-only artifact"
               in problem for problem in problems)


def test_contrast_and_time_course_boundaries():
    assert m._time_course_class(0.002, 0.0005) == "REGENERATED"
    assert m._time_course_class(0.002, 0.001) == "PERSISTENT_EFFECT"
    assert m._time_course_class(0.002, -0.5) == "PERSISTENT_EFFECT"
    assert m._time_course_class(0.0, 0.0) == "NO_INITIAL_EFFECT"
    assert m._time_course_class(-0.001, 0.0) == "NO_INITIAL_EFFECT"
    assert m._time_course_class(None, None) == "NO_INITIAL_EFFECT"
    assert m._contrast_class(0.01, 0.02, 1e-6) == "CAUSALLY_SUFFICIENT"
    assert m._contrast_class(-0.02, -0.01, 1e-6) == "SHAM_LARGER"
    assert m._contrast_class(-1e-6, 1e-6, 1e-6) == "NOT_SUFFICIENT"
    assert m._contrast_class(-0.01, 0.05, 1e-6) == "UNRESOLVED"


def test_block_label_is_void_when_any_gate_fails():
    assert m._block_label({"G1": {"pass": True}, "G2": {"pass": False}},
                          "CAUSALLY_SUFFICIENT") == "VOID"
    passing = {"G0": {"pass": True}}
    assert m._block_label(passing, "CAUSALLY_SUFFICIENT") == "SUBJECT_SIDE_SUFFICIENT"
    assert m._block_label(passing, "SHAM_LARGER") == "SUBJECT_SIDE_NOT_SUFFICIENT"
    assert m._block_label(passing, "NOT_SUFFICIENT") == "SUBJECT_SIDE_INERT"
    assert m._block_label(passing, "UNRESOLVED") == "INCONCLUSIVE"


# ---------------------------------------------------------------------------
# Synthetic block evaluation and --check
# ---------------------------------------------------------------------------

def test_valid_synthetic_block_passes_all_gates_and_check(tmp_path, monkeypatch):
    artifact, _, _ = _setup_block(tmp_path, monkeypatch)
    assert artifact["status"] == "RUN"
    assert set(artifact["gates"]) == {
        "G0_qualification_theory_layer_live",
        "G1_intervention_fired",
        "G2_single_variable",
        "G3_target_sham_distinct",
        "G4a_seeds_vary",
        "G4b_beliefs_live",
        "G4c_theory_layer_reachable",
        "G5_floor_measurable",
        "G6_endpoint_is_the_claim",
        "G7_residual_state_named",
    }
    assert all(gate["pass"] for gate in artifact["gates"].values())
    assert artifact["contrast_class"] == "CAUSALLY_SUFFICIENT"
    assert artifact["block_label"] == "SUBJECT_SIDE_SUFFICIENT"
    assert artifact["time_course"]["class"] == "REGENERATED"
    assert artifact["primary_cycle"] == 110
    assert artifact["endpoint"] == m.ENDPOINT
    assert artifact["gates"]["G5_floor_measurable"]["floor"] == 1e-6
    assert m.check() == []


def test_primary_contrast_uses_cycle_110_and_late_is_time_course(tmp_path,
                                                                monkeypatch):
    artifact, _, _ = _setup_block(tmp_path, monkeypatch)
    expected_c = []
    for index in range(5):
        causal = round(0.010 + 0.001 * index, 6)
        sham = 0.002
        expected_c.append(round(causal - sham, 6))
    assert artifact["contrast_c"]["values"] == expected_c
    assert len(artifact["time_course"]["per_seed_late_causal_delta"]) == 5
    assert artifact["time_course"]["early_mean_causal_delta"] != (
        artifact["time_course"]["late_mean_causal_delta"])
    for row in artifact["seed_rows"]:
        assert row["causal_delta"] == row["contrast_c"] + row["sham_delta"]
        assert row["live_beliefs"]["control"]["cycle_110"] >= 1
        assert row["live_beliefs"]["control"]["cycle_200"] >= 1


def test_check_without_grant_reports_failure_and_blocks_cells(
        tmp_path, monkeypatch, capsys):
    _setup_block(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "GRANT_DOC", tmp_path / "missing-grant.md")
    problems = m.check()
    assert any("grant" in problem for problem in problems)
    assert m.main(["--check"]) == 1
    out = capsys.readouterr().out
    assert "FAILED" in out
    assert "grant" in out

    # --qualify and --measure must stop at the grant gate without running.
    assert m.main(["--qualify"]) == 2
    err = capsys.readouterr().err
    assert "BLOCKED" in err and "grant" in err
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0])]) == 2
    err = capsys.readouterr().err
    assert "BLOCKED" in err and "grant" in err


def test_grant_must_name_prereg_and_sha(tmp_path, monkeypatch):
    doc = tmp_path / "grant-v2.md"
    doc.write_text("Dated 2026-12-18. Granted.", encoding="utf-8")
    monkeypatch.setattr(m, "GRANT_DOC", doc)
    assert m._grant_present() is False
    assert m.main(["--qualify"]) == 2
    doc.write_text("Names %s but no hash." % m.PREREG_DOC.name,
                   encoding="utf-8")
    assert m._grant_present() is False
    doc.write_text("%s %s" % (m.PREREG_DOC.name, m._prereg_sha256()),
                   encoding="utf-8")
    assert m._grant_present() is True


def test_measure_requires_passed_qualification(tmp_path, monkeypatch, capsys):
    _grant_file(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "QUALIFICATION_DIR",
                        tmp_path / "parts" / "qualification")
    monkeypatch.setattr(m, "PRIMARY_DIR", tmp_path / "parts" / "primary")

    # No qualification parts at all -> refuse.
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0])]) == 2
    err = capsys.readouterr().err
    assert "BLOCKED" in err and "qualification" in err
    assert not m.PRIMARY_DIR.exists()

    # Qualification parts present but G0 fails -> refuse.
    qual = _qual_parts()
    qual[m.QUALIFICATION_SEEDS[1]]["live_beliefs_cycle_110"] = 0
    _write_parts(qual, {})
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0])]) == 2
    err = capsys.readouterr().err
    assert "BLOCKED" in err and "G0" in err
    assert not m.PRIMARY_DIR.exists()


def test_measure_refuses_off_protocol_seed_or_cycles(tmp_path, monkeypatch,
                                                      capsys):
    _grant_file(tmp_path, monkeypatch)
    assert m.main(["--measure", "--seed", "20261100"]) == 2
    err = capsys.readouterr().err
    assert "not a V2 primary seed" in err
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[1]),
                   "--replicate"]) == 2
    err = capsys.readouterr().err
    assert "replicate seed" in err
    assert m.main(["--measure", "--seed", str(m.PRIMARY_SEEDS[0]),
                   "--cycles", "40"]) == 2
    err = capsys.readouterr().err
    assert "fixes cycles at 200" in err


def test_check_refuses_changed_preregistration(tmp_path, monkeypatch):
    artifact, _, _ = _setup_block(tmp_path, monkeypatch)
    artifact["prereg_sha256"] = "0" * 64
    _write_artifact(artifact)
    problems = m.check()
    assert any("prereg_sha256" in problem for problem in problems)


def test_check_refuses_missing_qualification(tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    (m.QUALIFICATION_DIR / ("seed_%s.json" % m.QUALIFICATION_SEEDS[0])).unlink()
    problems = m.check()
    assert any("missing qualification part seed %s" % m.QUALIFICATION_SEEDS[0]
               in problem for problem in problems)


def test_check_refuses_run_artifact_when_g0_fails(tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.QUALIFICATION_DIR / ("seed_%s.json" % m.QUALIFICATION_SEEDS[0])
    part = json.loads(path.read_text(encoding="utf-8"))
    part["live_theories_cycle_110"] = 0
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("qualification" in problem.lower() or "G0" in problem
               for problem in problems)


def test_failed_qualification_artifact_checks_and_rejects_primary_parts(
        tmp_path, monkeypatch):
    _grant_file(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "QUALIFICATION_DIR",
                        tmp_path / "parts" / "qualification")
    monkeypatch.setattr(m, "PRIMARY_DIR", tmp_path / "parts" / "primary")
    monkeypatch.setattr(m, "ARTIFACT", tmp_path / "artifact.json")
    monkeypatch.setattr(m, "PAGE", tmp_path / "page.md")
    qual = _qual_parts()
    qual[m.QUALIFICATION_SEEDS[3]]["live_theories_cycle_200"] = 0
    qual[m.QUALIFICATION_SEEDS[3]]["pass"] = False
    _write_parts(qual, {})
    artifact = m.evaluate_block(qual, {})
    _write_artifact(artifact)
    assert m.check() == []

    _write_parts({}, _primary_parts())
    problems = m.check()
    assert any("primary parts present despite failed qualification"
               in problem for problem in problems)


def test_check_refuses_incomplete_seeds_and_cycles(tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.PRIMARY_DIR / (
        "seed_%s__intervention.json" % m.PRIMARY_SEEDS[1])
    saved = path.read_text(encoding="utf-8")
    path.unlink()
    problems = m.check()
    assert any("missing primary part seed %s arm intervention"
               % m.PRIMARY_SEEDS[1] in problem for problem in problems)
    path.write_text(saved, encoding="utf-8")

    part = json.loads(path.read_text(encoding="utf-8"))
    part["cycles"] = 40
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("cycles do not match the artifact" in problem
               for problem in problems)


def test_check_refuses_part_prereg_tamper(tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.QUALIFICATION_DIR / ("seed_%s.json" % m.QUALIFICATION_SEEDS[0])
    part = json.loads(path.read_text(encoding="utf-8"))
    part["prereg_sha256"] = "0" * 64
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("prereg_sha256" in problem and "qualification" in problem
               for problem in problems)


def test_check_refuses_gate_mismatch_and_page_mismatch(tmp_path, monkeypatch):
    artifact, _, _ = _setup_block(tmp_path, monkeypatch)
    artifact["gates"]["G3_target_sham_distinct"]["pass"] = False
    m.ARTIFACT.write_text(
        json.dumps(artifact, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    problems = m.check()
    assert any("gate G3_target_sham_distinct" in problem
               or "gates do not match recomputed" in problem
               for problem in problems)


def test_check_refuses_page_that_does_not_match_artifact(tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    m.PAGE.write_text("hand-edited page\n", encoding="utf-8")
    problems = m.check()
    assert any("page does not match the rendered artifact" in problem
               for problem in problems)


def test_check_refuses_missing_replicate_and_bad_replicate_gate(
        tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.PRIMARY_DIR / (
        "seed_%s__sham__replicate.json" % m.REPLICATE_SEED)
    path.unlink()
    problems = m.check()
    assert any("missing replicate part seed %s arm sham"
               % m.REPLICATE_SEED in problem for problem in problems)


def test_evaluate_block_rejects_part_cycles_mismatch(tmp_path, monkeypatch):
    qual = _qual_parts()
    primary = _primary_parts()
    primary[(m.PRIMARY_SEEDS[0], "control", False)]["cycles"] = 40
    with pytest.raises(ValueError, match="cycles"):
        m.evaluate_block(qual, primary)


def test_missing_causal_delta_fails_g4a_and_g6(tmp_path, monkeypatch):
    qual = _qual_parts()
    primary = _primary_parts()
    primary[(m.PRIMARY_SEEDS[0], "intervention", False)][
        "arm_result"]["primary_transfer"]["organica"]["log_loss"] = None
    artifact = m.evaluate_block(qual, primary)
    assert artifact["gates"]["G4a_seeds_vary"]["pass"] is False
    assert artifact["gates"]["G6_endpoint_is_the_claim"]["pass"] is False
    assert artifact["block_label"] == "VOID"
    page = m._render_page(artifact)
    assert "Block label:** `VOID`" in page


def test_check_rejects_primary_part_without_passed_qualification_link(
        tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.PRIMARY_DIR / (
        "seed_%s__control.json" % m.PRIMARY_SEEDS[0])
    part = json.loads(path.read_text(encoding="utf-8"))
    part["qualification_passed"] = False
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("qualification_passed is not true" in problem
               for problem in problems)


def test_check_rejects_primary_part_with_wrong_qualification_digest(
        tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.PRIMARY_DIR / (
        "seed_%s__sham.json" % m.PRIMARY_SEEDS[2])
    part = json.loads(path.read_text(encoding="utf-8"))
    part["qualification_digest"] = "0" * 64
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("qualification_digest does not match" in problem
               for problem in problems)


def test_check_rejects_malformed_artifact_and_part_json(tmp_path,
                                                        monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    m.ARTIFACT.write_text("{", encoding="utf-8")
    problems = m.check()
    assert any("could not read artifact" in problem for problem in problems)

    artifact, _, _ = _setup_block(tmp_path, monkeypatch)
    path = m.QUALIFICATION_DIR / (
        "seed_%s.json" % m.QUALIFICATION_SEEDS[0])
    path.write_text("{", encoding="utf-8")
    problems = m.check()
    assert any("could not load qualification parts" in problem
               for problem in problems)
    assert any("missing qualification part seed %s"
               % m.QUALIFICATION_SEEDS[0] in problem
               for problem in problems)
    assert artifact["status"] == "RUN"


def test_check_rejects_stale_pass_and_wrong_stimulus_fields(
        tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    path = m.QUALIFICATION_DIR / (
        "seed_%s.json" % m.QUALIFICATION_SEEDS[1])
    part = json.loads(path.read_text(encoding="utf-8"))
    part["pass"] = False
    part["stimulus_events"] = 999
    part["events_per_cycle"] = 4
    path.write_text(json.dumps(part, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
    problems = m.check()
    assert any("pass does not match its live counts" in problem
               for problem in problems)
    assert any("stimulus_events does not match the protocol" in problem
               for problem in problems)
    assert any("events_per_cycle does not match the protocol" in problem
               for problem in problems)


def test_check_rejects_extra_primary_and_qualification_parts(
        tmp_path, monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    extra_primary = m.PRIMARY_DIR / "seed_20261100__control.json"
    extra_primary.write_text(json.dumps({
        "seed": 20261100, "arm": "control", "replicate": False,
        "cycles": m.FULL_CYCLES, "prereg_sha256": m._prereg_sha256(),
        "qualification_passed": True, "arm_result": {},
    }) + "\n", encoding="utf-8")
    extra_qual = m.QUALIFICATION_DIR / "seed_20350199.json"
    extra_qual.write_text(json.dumps(_qual_part(20350199, 5)) + "\n",
                          encoding="utf-8")
    problems = m.check()
    assert any("unexpected primary part" in problem for problem in problems)
    assert any("unexpected qualification part seed 20350199" in problem
               for problem in problems)


def test_g5_floor_includes_contrast_replicate_difference(tmp_path,
                                                        monkeypatch):
    artifact, qual, primary = _setup_block(tmp_path, monkeypatch)
    assert artifact["floor"] == 1e-6
    primary[(m.REPLICATE_SEED, "intervention", True)][
        "arm_result"]["primary_transfer"]["organica"]["log_loss"] = 1.0101
    primary[(m.REPLICATE_SEED, "sham", True)][
        "arm_result"]["primary_transfer"]["organica"]["log_loss"] = 1.0019
    evaluated = m.evaluate_block(qual, primary)
    # Primary: causal=0.010, sham=0.002, C=0.008.
    # Replicate: causal=0.0101, sham=0.0019, C=0.0082.
    # Each arm and causal/sham delta differs by 0.0001, while C differs by
    # 0.0002, so the floor must cover the contrast difference.
    assert evaluated["floor"] == pytest.approx(0.0002, abs=1e-6)
    assert evaluated["floor"] > 0.0001


def test_check_rejects_changed_preregistration_document(tmp_path,
                                                        monkeypatch):
    _setup_block(tmp_path, monkeypatch)
    altered = tmp_path / m.PREREG_DOC.name
    altered.write_bytes(m.PREREG_DOC.read_bytes() + b"\n")
    monkeypatch.setattr(m, "PREREG_DOC", altered)
    problems = m.check()
    assert any("artifact prereg_sha256 does not match the pre-registration"
               in problem for problem in problems)
    assert any("prereg_sha256" in problem and "qualification" in problem
               for problem in problems)


def test_protocol_seed_rotation_and_cycles_are_enforced_without_running():
    with pytest.raises(ValueError, match="qualification seed"):
        m.run_qualification_seed(20350106, 1)
    with pytest.raises(ValueError, match="qualification seed"):
        m.run_qualification_seed(20261100, 0)
    with pytest.raises(ValueError, match="cycles"):
        m.run_qualification_seed(20350106, 0, cycles=40)
    with pytest.raises(ValueError, match="primary seed"):
        m.run_primary_seed(20261100)
    with pytest.raises(ValueError, match="replicate seed"):
        m.run_primary_seed(m.PRIMARY_SEEDS[1], replicate=True)
    with pytest.raises(ValueError, match="cycles"):
        m.run_primary_seed(m.PRIMARY_SEEDS[0], cycles=40)
    with pytest.raises(ValueError, match="cycles"):
        m.evaluate_block(_qual_parts(), _primary_parts(), cycles=40)
    with pytest.raises(ValueError, match="cycles"):
        m.evaluate_qualification(_qual_parts(), cycles=40)


def test_check_rejects_artifact_cycles_off_protocol(tmp_path, monkeypatch):
    artifact, _, _ = _setup_block(tmp_path, monkeypatch)
    artifact["cycles"] = 40
    _write_artifact(artifact)
    problems = m.check()
    assert any("do not match the protocol (expected 200)" in problem
               for problem in problems)


def test_g2_rejects_zero_observations_or_metadata_mismatch(
        tmp_path, monkeypatch):
    _, qual, primary = _setup_block(tmp_path, monkeypatch)
    primary[(m.PRIMARY_SEEDS[0], "intervention", False)][
        "arm_result"]["rows"]["observe_env"] = 0
    evaluated = m.evaluate_block(qual, primary)
    assert evaluated["gates"]["G2_single_variable"]["details"][0]["pass"] is False
    assert evaluated["gates"]["G2_single_variable"]["pass"] is False
    assert evaluated["block_label"] == "VOID"

    second = tmp_path / "second"
    second.mkdir()
    _, qual2, primary2 = _setup_block(second, monkeypatch)
    primary2[(m.PRIMARY_SEEDS[0], "sham", False)][
        "sham_tag"] = "different_sham"
    evaluated2 = m.evaluate_block(qual2, primary2)
    detail = evaluated2["gates"]["G2_single_variable"]["details"][0]
    assert detail["same_stimulus_metadata"] is False
    assert evaluated2["gates"]["G2_single_variable"]["pass"] is False

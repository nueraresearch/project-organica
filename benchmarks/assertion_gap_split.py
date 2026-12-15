"""Path 1 diagnostic -- reproduce the assertion gap and split the loss.

Gate 13 (acquisition sufficiency) asks whether the world's law edges are in the
organism's ASSERTED structure after acquisition.  The archived record says it
fails on every inspected seed (0-3 of 112).  This harness re-measures one seed
(default 20261100, the exploratory seed) on the current build and partitions
the world's law edges at the horizon into named outcomes, using the engine's own
rules at 0.16.1:

  * ``asserted_via_prediction``          in the final cycle's Layer-1 predictions
  * ``asserted_via_other_structure``     in ``structure_edges`` but not a prediction
  * ``lost_not_stored``                  no ``precedes`` row at the horizon
  * ``lost_thresholded``                 stored, count < PREDICTION_MIN_COUNT
  * ``lost_cooccurrence_floor``          stored >= min count, but the unordered pair
                                        co-occurs less than PREDICTION_COOCURRENCE_FLOOR
  * ``lost_cap``                         passes both filters, ranked below MAX_PREDICTIONS
  * ``lost_other``                       passes both filters and the cap, not asserted

The partition sums to the world-edge count.  Three readings are recorded:

  * ``gate13_horizon_shipped``     -- Gate 13's adopted horizon, the pre-registered
    end of acquisition (cycle 110), on the shipped ``MemoryService`` (temporal
    decay on).  ``docs/DECISION-GATE13-MEMORY.md`` (2026-12-15) sets the memory
    rule and ``docs/DECISION-GATE13-HORIZON.md`` (2026-12-15) sets the horizon.
  * ``retired_120_horizon_shipped`` -- cycle 120 on the shipped memory, the
    horizon Gate 13 used before ``DECISION-GATE13-HORIZON``; kept as a contrast.
  * ``observer_no_decay``           -- cycle 120 through the old gate memory
    class, ``_CountingMemoryService``.  That class inherits from
    ``ObservingMemoryService``, whose ``decay_temporal_edges`` is a no-op; it is
    kept here as the historical contrast, not as Gate 13's reading.

This is a diagnostic reading of one seed: no threshold is fitted, no engine
file is edited, and the only hard checks are that the harness reading equals
Gate 13's own output and that the categories sum to the world-edge count.
Scratch database only.

    python -m benchmarks.assertion_gap_split --seed 20261100
    python -m benchmarks.assertion_gap_split --write
    python -m benchmarks.assertion_gap_split --check
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks import engine_stamp                      # noqa: E402
from benchmarks.acquisition_compositional import (       # noqa: E402
    EVENTS_PER_CYCLE, PHASE_ACQUISITION, generate_compositional_world)
from benchmarks.acquisition_harness import (             # noqa: E402
    GATE13_CYCLES, SHORT_CYCLES, _CountingMemoryService,
    _world_compositional_edges, asserted_fingerprint,
    gate_acquisition_sufficiency)
from benchmarks.acquisition_runner import structure_edges  # noqa: E402
from organica.memory import MemoryService                # noqa: E402
from organica.paths import temp_db                       # noqa: E402
from organica.sleep import SleepService                  # noqa: E402

ARTIFACT = ROOT / "docs" / "assertion_gap_split.json"
DEFAULT_SEED = 20261100
ACQUISITION_HORIZON = PHASE_ACQUISITION[1]
CATEGORIES = (
    "asserted_via_prediction",
    "asserted_via_other_structure",
    "lost_not_stored",
    "lost_thresholded",
    "lost_cooccurrence_floor",
    "lost_cap",
    "lost_other",
)
TYPE_NAMES = ("prediction_candidate", "process_candidate", "loop_candidate",
              "hypothesis", "workflow_concept", "dream",
              "concept_candidate", "phrase_candidate")


def _replay_admitted(svc, precedes: dict, cooc: dict) -> set[tuple[str, str]]:
    """Replay one Layer-1 admission on a snapshot, using the engine's rules.

    Mirrors ``_build_predictions`` at 0.16.1: keep pairs whose temporal count is
    at least PREDICTION_MIN_COUNT and whose unordered co-occurrence count is at
    least PREDICTION_COOCURRENCE_FLOOR, sort by descending count with the
    source/target tie-break, keep the first MAX_PREDICTIONS.
    """
    admitted = []
    for (a, b), count in precedes.items():
        if count < svc.PREDICTION_MIN_COUNT:
            continue
        pair = tuple(sorted((a, b)))
        if cooc.get(pair, 0) < svc.PREDICTION_COOCURRENCE_FLOOR:
            continue
        admitted.append((a, b, count))
    admitted.sort(key=lambda row: (-row[2], row[0], row[1]))
    return {(a, b) for a, b, _c in admitted[:svc.MAX_PREDICTIONS]}


def run(seed: int = DEFAULT_SEED, cycles: int = GATE13_CYCLES,
        memory_cls=MemoryService) -> dict:
    world = generate_compositional_world(seed=seed, cycles=cycles)
    events_text = world["events"]
    trainable = world["trainable"]
    acq_lo, acq_hi = PHASE_ACQUISITION
    acq_event_lo = acq_lo * EVENTS_PER_CYCLE
    acq_event_hi = acq_hi * EVENTS_PER_CYCLE

    db = temp_db("assertion_gap_%d_%d.db" % (seed, cycles))
    db.unlink(missing_ok=True)
    mem = memory_cls(db_path=str(db))
    svc = SleepService(mem)
    snapshot = None
    last_report = None
    # The cycle boundaries where a sleep cycle actually runs, mirroring the
    # gate loop: a withheld event at a boundary is skipped before the cycle.
    boundaries = [
        i for i in range(len(events_text))
        if (i + 1) % EVENTS_PER_CYCLE == 0
        and not (acq_event_lo <= i < acq_event_hi and not trainable[i])
    ]
    final_boundary = boundaries[-1]
    try:
        for i, (text, train_flag) in enumerate(zip(events_text, trainable)):
            in_acq = acq_event_lo <= i < acq_event_hi
            if in_acq and not train_flag:
                continue
            if i % EVENTS_PER_CYCLE == 0:
                mem.current_cycle = i // EVENTS_PER_CYCLE
            source = "env_acq" if in_acq else "env"
            mem.store(text, event_type="observe", source=source)
            if (i + 1) % EVENTS_PER_CYCLE == 0:
                if i == final_boundary:
                    snapshot = {
                        "precedes": {(a, b): c for a, b, c in
                                     mem.temporal_edges(min_count=1)},
                        "cooc": {(a, b): c for a, b, c in
                                 mem.cooccurrences(min_count=1)},
                    }
                last_report = svc.run_sleep_cycle()

        prior = svc._load_prior_candidates()
        asserted = structure_edges(prior)
        asserted_pairs = {(a, b) for a, targets in asserted.items()
                          for b in targets}
        world_edges = _world_compositional_edges(world)
        covered_asserted = world_edges & asserted_pairs
        raw_pairs = {(a, b) for a, b, _c in mem.temporal_edges(min_count=1)}
        covered_raw = world_edges & raw_pairs
        asserted_by_type = {}
        for type_name in TYPE_NAMES:
            subset = [c for c in prior if c.get("type") == type_name]
            edges = structure_edges(subset)
            pairs = {(a, b) for a, targets in edges.items() for b in targets}
            asserted_by_type[type_name] = len(world_edges & pairs)
    finally:
        mem.close()
        db.unlink(missing_ok=True)

    precedes = snapshot["precedes"]
    cooc = snapshot["cooc"]
    pred_pairs = {(p.source, p.target) for p in last_report.predictions}
    admitted = _replay_admitted(svc, precedes, cooc)

    threshold = int(svc.PREDICTION_MIN_COUNT)
    floor = int(svc.PREDICTION_COOCURRENCE_FLOOR)
    cap = int(svc.MAX_PREDICTIONS)

    rows = []
    for a, b in sorted(world_edges):
        count = int(precedes.get((a, b), 0))
        pair = tuple(sorted((a, b)))
        cooc_count = int(cooc.get(pair, 0))
        if (a, b) in pred_pairs:
            category = "asserted_via_prediction"
        elif (a, b) in asserted_pairs:
            category = "asserted_via_other_structure"
        elif count == 0:
            category = "lost_not_stored"
        elif count < threshold:
            category = "lost_thresholded"
        elif cooc_count < floor:
            category = "lost_cooccurrence_floor"
        elif (a, b) not in admitted:
            category = "lost_cap"
        else:
            category = "lost_other"
        rows.append({
            "source": a,
            "target": b,
            "category": category,
            "temporal_count_at_horizon": count,
            "cooccurrence_count": cooc_count,
            "admitted_at_horizon": (a, b) in admitted,
        })

    counts = {name: 0 for name in CATEGORIES}
    for row in rows:
        counts[row["category"]] += 1

    n_world = len(world_edges)
    asserted_coverage = round(len(covered_asserted) / n_world, 6)
    return {
        "reading": "assertion-gap split (diagnostic, one seed, no gate decided here)",
        "seed": seed,
        "cycles": cycles,
        "memory_class": memory_cls.__name__,
        "horizon": "state the final sleep cycle reads (cycle %d), before it runs"
                   % cycles,
        "world": "compositional acquisition world",
        "world_edges": n_world,
        "covered_asserted": len(covered_asserted),
        "covered_raw_temporal": len(covered_raw),
        "asserted_coverage": asserted_coverage,
        "raw_temporal_coverage": round(len(covered_raw) / n_world, 6),
        "gate13_verdict": "FAIL" if asserted_coverage < 0.5 else "PASS",
        "asserted_edges_total": len(asserted_pairs),
        "asserted_fingerprint": asserted_fingerprint(asserted_pairs),
        "asserted_world_edges_by_type": asserted_by_type,
        "predictions_in_final_cycle": len(pred_pairs),
        "replay_matches_report": pred_pairs == admitted,
        "rules": {
            "engine_version": "0.16.1",
            "prediction_min_count": threshold,
            "prediction_cooccurrence_floor": floor,
            "max_predictions": cap,
        },
        "categories": counts,
        "category_rows": rows,
    }


def readings(seed: int = DEFAULT_SEED) -> dict:
    out = {
        "gate13_horizon_shipped": run(
            seed=seed, cycles=GATE13_CYCLES, memory_cls=MemoryService),
        "retired_120_horizon_shipped": run(
            seed=seed, cycles=SHORT_CYCLES, memory_cls=MemoryService),
        "observer_no_decay": run(
            seed=seed, cycles=SHORT_CYCLES, memory_cls=_CountingMemoryService),
    }
    # Gate 13's own output must equal the shipped-memory reading at the gate
    # horizon, field for field on the quantities the gate reports.
    gate = gate_acquisition_sufficiency(seed=seed)
    shipped = out["gate13_horizon_shipped"]
    out["gate_agreement"] = {
        "gate_cycles": gate.get("cycles"),
        "reading_cycles": shipped["cycles"],
        "gate_covered_asserted": gate["covered_asserted_edges"],
        "reading_covered_asserted": shipped["covered_asserted"],
        "gate_asserted_fingerprint": gate["asserted_fingerprint"],
        "reading_asserted_fingerprint": shipped["asserted_fingerprint"],
        "gate_memory_class": gate.get("memory_class"),
        "gate_temporal_decay": gate.get("temporal_decay"),
        "equal": (gate["covered_asserted_edges"] == shipped["covered_asserted"]
                  and gate["asserted_fingerprint"] == shipped["asserted_fingerprint"]
                  and gate.get("temporal_decay") is True
                  and gate.get("cycles") == shipped["cycles"]),
    }
    return {
        "seed": seed,
        "readings": out,
        "sums_check": all(sum(r["categories"].values()) == r["world_edges"]
                          for name, r in out.items()
                          if name in ("gate13_horizon_shipped",
                                      "retired_120_horizon_shipped",
                                      "observer_no_decay")),
    }


def validate(artifact: dict) -> list[str]:
    problems = []
    recomputed = readings(seed=artifact["seed"])
    if artifact.get("sums_check") != recomputed.get("sums_check"):
        problems.append("sums_check does not match a fresh run")
    if (artifact.get("readings") or {}).get("gate_agreement") != \
            recomputed["readings"]["gate_agreement"]:
        problems.append("gate_agreement does not match a fresh run")
    for key in ("gate13_horizon_shipped", "retired_120_horizon_shipped",
                "observer_no_decay"):
        old = (artifact.get("readings") or {}).get(key) or {}
        new = recomputed["readings"][key]
        for field in ("world_edges", "covered_asserted", "covered_raw_temporal",
                      "asserted_coverage", "raw_temporal_coverage",
                      "gate13_verdict", "asserted_edges_total",
                      "asserted_fingerprint", "asserted_world_edges_by_type",
                      "categories", "rules", "replay_matches_report"):
            if old.get(field) != new.get(field):
                problems.append("%s.%s does not match a fresh run" % (key, field))
    if not recomputed["readings"]["gate_agreement"]["equal"]:
        problems.append("the harness reading does not equal Gate 13's output")
    if not recomputed["sums_check"]:
        problems.append("the categories do not sum to the world-edge count")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    if args.check:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        problems = validate(artifact)
        if problems:
            raise SystemExit("FAIL: " + "; ".join(problems))
        print("assertion gap split ok: seed %d" % artifact["seed"])
        return 0

    result = readings(seed=args.seed)
    if args.write:
        ARTIFACT.write_text(json.dumps(engine_stamp.stamp(result), indent=1) + "\n",
                            encoding="utf-8")
    for name, row in result["readings"].items():
        if "cycles" not in row:
            continue
        print("%-28s cycles=%d memory=%s asserted=%d/%d (%.1f%%, %s) raw=%d"
              % (name, row["cycles"], row["memory_class"], row["covered_asserted"],
                 row["world_edges"], 100 * row["asserted_coverage"],
                 row["gate13_verdict"], row["covered_raw_temporal"]))
        for cat in CATEGORIES:
            if row["categories"][cat]:
                print("    %-28s %d" % (cat, row["categories"][cat]))
        print("    by type:", row["asserted_world_edges_by_type"])
    print("gate agreement:", result["readings"]["gate_agreement"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

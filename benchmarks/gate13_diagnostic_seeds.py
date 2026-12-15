"""Gate 13 on the six diagnostic seeds under the adopted memory rule.

``docs/DECISION-GATE13-MEMORY.md`` (2026-12-15) fixes the rule: Gate 13 runs on
the shipped ``MemoryService`` with temporal decay on.  This harness re-measures
the six diagnostic preflight seeds ``20261100``-``20261105`` under that rule and
also keeps the old observer reading (``_CountingMemoryService``, decay disabled)
beside it, so the change is visible per seed.

Per seed it records:

  * the gate's own output at its default 120-cycle horizon (shipped memory);
  * the shipped-memory split at the 110-cycle acquisition horizon (from
    ``benchmarks.assertion_gap_split``);
  * the old observer reading as a historical contrast.

The block decides nothing beyond the rule already recorded: it reports numbers,
and ``--check`` verifies the artifact against a fresh run.

    python -m benchmarks.gate13_diagnostic_seeds --write
    python -m benchmarks.gate13_diagnostic_seeds --render
    python -m benchmarks.gate13_diagnostic_seeds --check
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks import engine_stamp                      # noqa: E402
from benchmarks.assertion_gap_split import CATEGORIES, readings  # noqa: E402

ARTIFACT = ROOT / "docs" / "gate13_diagnostic_seeds.json"
DOC = ROOT / "docs" / "GATE13-REMEASURE.md"
DECISION = "docs/DECISION-GATE13-MEMORY.md"
PARTS = ROOT / "docs" / "gate13_diagnostic_seeds_parts"
SEEDS = tuple(20261100 + i for i in range(6))


def _row_cached(seed: int) -> dict:
    path = PARTS / ("%d.json" % seed)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    row = _row(seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")
    return row


def _row(seed: int) -> dict:
    result = readings(seed)
    readings_ = result["readings"]
    gate = readings_["gate13_default_shipped"]
    acq = readings_["acquisition_horizon_shipped"]
    observer = readings_["observer_no_decay"]
    agreement = readings_["gate_agreement"]
    return {
        "seed": seed,
        "gate_asserted": gate["covered_asserted"],
        "gate_coverage": gate["asserted_coverage"],
        "gate_verdict": gate["gate13_verdict"],
        "gate_asserted_edges": gate["asserted_edges_total"],
        "gate_fingerprint": gate["asserted_fingerprint"],
        "acquisition_asserted": acq["covered_asserted"],
        "acquisition_coverage": acq["asserted_coverage"],
        "acquisition_verdict": acq["gate13_verdict"],
        "observer_asserted": observer["covered_asserted"],
        "observer_coverage": observer["asserted_coverage"],
        "observer_verdict": observer["gate13_verdict"],
        "split": acq["categories"],
        "asserted_by_type": acq["asserted_world_edges_by_type"],
        "gate_agreement": agreement["equal"],
        "replay_matches_report": acq["replay_matches_report"] and gate["replay_matches_report"],
    }


def build(workers: int = 1, fresh: bool = False) -> dict:
    if fresh:
        for seed in SEEDS:
            (PARTS / ("%d.json" % seed)).unlink(missing_ok=True)
    if workers > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(_row_cached, SEEDS))
    else:
        rows = [_row_cached(seed) for seed in SEEDS]
    rules = {
        "gate13_memory": "_GateMemoryService (shipped MemoryService, temporal decay on)",
        "gate13_threshold": 0.5,
        "gate13_cycles": 120,
        "acquisition_horizon_cycles": 110,
        "observer_contrast_memory": "_CountingMemoryService (decay no-op)",
        "prediction_min_count": 5,
        "prediction_cooccurrence_floor": 35,
        "max_predictions": 112,
    }
    return {
        "reading": "Gate 13 on the six diagnostic seeds under DECISION-GATE13-MEMORY",
        "decision": DECISION,
        "seeds": list(SEEDS),
        "rules": rules,
        "rows": rows,
        "summary": {
            "n": len(rows),
            "world_edges": 112,
            "gate_pass_shipped": sum(1 for r in rows if r["gate_verdict"] == "PASS"),
            "gate_pass_observer": sum(1 for r in rows if r["observer_verdict"] == "PASS"),
            "acquisition_pass_shipped": sum(
                1 for r in rows if r["acquisition_verdict"] == "PASS"),
            "gate_mean_coverage": round(
                sum(r["gate_coverage"] for r in rows) / len(rows), 6),
            "acquisition_mean_coverage": round(
                sum(r["acquisition_coverage"] for r in rows) / len(rows), 6),
            "observer_mean_coverage": round(
                sum(r["observer_coverage"] for r in rows) / len(rows), 6),
            "asserted_via_prediction_total": sum(
                r["split"]["asserted_via_prediction"] for r in rows),
            "all_gate_agreement": all(r["gate_agreement"] for r in rows),
            "all_sums_ok": all(sum(r["split"].values()) == 112 for r in rows),
        },
    }


def validate(artifact: dict, workers: int = 1) -> list[str]:
    problems = []
    fresh = build(workers=workers, fresh=True)
    if artifact.get("summary") != fresh["summary"]:
        problems.append("the summary does not match a fresh run")
    if artifact.get("rows") != fresh["rows"]:
        problems.append("the rows do not match a fresh run")
    if artifact.get("rules") != fresh["rules"]:
        problems.append("the rules do not match a fresh run")
    if not fresh["summary"]["all_gate_agreement"]:
        problems.append("a gate reading disagrees with the harness")
    if not fresh["summary"]["all_sums_ok"]:
        problems.append("a split does not sum to the world-edge count")
    return problems


def render(artifact: dict) -> str:
    summary = artifact["summary"]
    lines = [
        "# Gate 13 re-measured on the six diagnostic seeds",
        "",
        "Generated from `docs/gate13_diagnostic_seeds.json` by "
        "`python -m benchmarks.gate13_diagnostic_seeds --render`. Do not edit by hand.",
        "",
        "Decision: `%s` (2026-12-15). Gate 13 runs on the shipped memory, temporal "
        "decay on, at the frozen 0.50 threshold." % artifact["decision"],
        "",
        "Build `0.16.1`; compositional acquisition world; world edges 112; gate horizon "
        "120 cycles; acquisition horizon 110 cycles.",
        "",
        "| Seed | Gate asserted (shipped, 120) | Gate verdict | Split asserted, 110 | Split lost: co-occurrence floor | Old observer asserted (120) | Old observer verdict |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in artifact["rows"]:
        lines.append(
            "| %d | %d / 112 = %.1f %% | %s | %d | %d | %d / 112 = %.1f %% | %s |"
            % (row["seed"], row["gate_asserted"], 100 * row["gate_coverage"],
               row["gate_verdict"], row["acquisition_asserted"],
               row["split"]["lost_cooccurrence_floor"], row["observer_asserted"],
               100 * row["observer_coverage"], row["observer_verdict"]))
    lines += [
        "",
        "## Summary",
        "",
        "- Shipped-memory gate passes: **%d / %d** (mean coverage %.1f %%); at the "
        "110-cycle acquisition horizon: **%d / %d** (mean %.1f %%)."
        % (summary["gate_pass_shipped"], summary["n"],
           100 * summary["gate_mean_coverage"], summary["acquisition_pass_shipped"],
           summary["n"], 100 * summary["acquisition_mean_coverage"]),
        "- Old observer reading (decay no-op): passes **%d / %d**, mean coverage "
        "%.1f %%." % (summary["gate_pass_observer"], summary["n"],
                      100 * summary["observer_mean_coverage"]),
        "- World edges asserted through a Layer-1 prediction, all seeds: **%d**."
        % summary["asserted_via_prediction_total"],
        "",
        "## Reading the table",
        "",
        "Asserted coverage on the shipped memory comes from `loop_candidate` "
        "structures (and, on some seeds, `dream` structures); Layer-1 predictions "
        "contribute none, because every world edge is a cross-cell pair whose "
        "co-occurrence count is 0, below `PREDICTION_COOCURRENCE_FLOOR = 35`. "
        "Every world edge is stored in raw temporal memory on every seed. No "
        "storage loss and no threshold loss occurs; the lost edges are lost to the "
        "co-occurrence floor.",
        "",
        "The old observer column is the same seed measured through "
        "`_CountingMemoryService`, whose `decay_temporal_edges` is a no-op. It is "
        "kept for comparison; it is not Gate 13's reading after the decision.",
        "",
        "## Limits",
        "",
        "Six diagnostic preflight seeds, one world family, one build. These are "
        "re-measurements, not a new pre-registration and not a re-scoring of the "
        "archived acquisition verdicts; those remain as recorded.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--render", action="store_true")
    group.add_argument("--check", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)

    if args.render:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        page = render(artifact)
        if "{" in page or "}" in page:
            raise SystemExit("the page contains a brace; refusing to write it")
        DOC.write_text(page, encoding="utf-8")
        print("rendered %s" % DOC.name)
        return 0
    if args.check:
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        problems = validate(artifact, workers=args.workers)
        if artifact.get("decision") != DECISION or not (ROOT / DECISION).exists():
            problems.append("the decision record is missing or not the recorded one")
        if problems:
            raise SystemExit("FAIL: " + "; ".join(problems))
        print("gate13 diagnostic seeds ok: %s" % artifact["summary"])
        return 0

    artifact = build(workers=args.workers)
    problems = []
    if not artifact["summary"]["all_gate_agreement"]:
        problems.append("a gate reading disagrees with the harness")
    if not artifact["summary"]["all_sums_ok"]:
        problems.append("a split does not sum to the world-edge count")
    if problems:
        raise SystemExit("refusing to write: " + "; ".join(problems))
    ARTIFACT.write_text(json.dumps(engine_stamp.stamp(artifact), indent=1) + "\n",
                        encoding="utf-8")
    print("wrote %s: %s" % (ARTIFACT.name, artifact["summary"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

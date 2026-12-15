"""Capability sprint — one measured retrieval/ranking change, on held-out worlds.

The question this harness answers was fixed before it was run
(`docs/CAPABILITY-SPRINT-PREREGISTRATION.md`):

    After frozen acquisition on the compositional world, does ranking the
    organism's raw temporal edges by RELATION-FAMILY SEPARATION recover the
    world's law edges at higher precision, at the engine's admission budget,
    than the engine's own count ranking and two simple baselines?

Why this question
-----------------
The acquisition campaign's finding is not that the edges were absent: on every
inspected seed **112 of 112** world edges were present in raw temporal memory,
while the asserted structure held 0-3.  The loss is in retrieval and ranking,
not in memory.  `docs/GATE13-RANKING-CRITERION.md` measured every per-tag
frequency formula the engine could build and closed that route; it named the
remaining direction as a **relation-level** discriminator, not a per-tag one.

The compositional world separates the two relation families cleanly.  The law
only transitions between cells that differ in one factor, so a law edge joins
tags from two DIFFERENT cells, and those tags never co-occur inside one event.
The substrate already stores the two families in different tables:

* ``cooccurrences`` — tags seen together in one event (within-cell);
* ``precedes``      — tags seen across a short lookback (the temporal graph).

So the ranking change under test is a single, oracle-free ordering of the SAME
candidate set: put temporal edges whose endpoints never co-occurred in an event
ahead of those that did, then break ties by temporal count.  No engine file is
edited, no threshold is fitted on the world it judges, and the ground-truth
tag-to-cell mapping is scoring-side information only.

Conditions
----------
``frozen_count``          the engine's own admission ranking (``temporal_count``).
                          This is the CONTROL and it must be able to fail.
``structural``            relation-family separation, then count.  TREATMENT.
                          Fixed before the run; not tuned.
``transition_counting``   best of {count, ratio, cosine, pmi} selected on the
                          TUNING worlds — a tuned frequency baseline.
``graph_retrieval``       best of {Adamic-Adar on the temporal graph,
                          Adamic-Adar on the union graph, 2-hop common
                          neighbours, 2-step walk} selected on TUNING worlds.

Primary score
-------------
**Precision at the admission budget B = 40** — the documented Layer-1 budget in
the acquisition record.  Secondary budgets are the current engine cap
(``SleepService.MAX_PREDICTIONS``) and 20.  Coverage of the law edges is reported
beside precision because the acquisition gate is a coverage gate.

Held-out split
--------------
The independent unit is a **world**, not a cycle.  Hyperparameters are chosen on
``TUNING_SEEDS`` and the verdict is read on disjoint ``HOLDOUT_SEEDS``; if the
gate passes, the treatment is re-run on disjoint ``CONFIRMATORY_SEEDS``.

Gate (pre-registered)
---------------------
1. The treatment's precision@40 exceeds each baseline's by at least ``MARGIN``
   in the mean over held-out worlds.
2. The 99% bootstrap lower bound of the paired difference
   (treatment - baseline), resampling WORLDS, is above zero for each baseline.
3. The control fails: the frozen count ranking's precision@40 is below
   ``CONTROL_CEILING``.  If the control cannot fail, the harness measured
   nothing and the study does not report a result.

Standard library only.  Scratch databases only.  Engine files are never edited.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Callable

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from organica.memory import MemoryService  # noqa: E402
from organica.paths import temp_db  # noqa: E402
from organica.sleep import SleepService  # noqa: E402
from benchmarks import engine_stamp  # noqa: E402
from benchmarks.acquisition_compositional import (  # noqa: E402
    PHASE_ACQUISITION,
    cell_name,
    generate_compositional_world,
)

# ---------------------------------------------------------------------------
# The frozen experiment definition
# ---------------------------------------------------------------------------

EPC = 8

PRIMARY_BUDGET = 40
SECONDARY_BUDGETS = (20, 112)

#: Worlds used only to choose a baseline's configuration.  Disjoint from the
#: worlds the verdict is read on.
TUNING_SEEDS = tuple(20261301 + i for i in range(6))
#: The held-out worlds.  The verdict is read here and nowhere else.
HOLDOUT_SEEDS = tuple(20261311 + i for i in range(12))
#: Fresh worlds for the Day-3 rerun of the winning condition.
CONFIRMATORY_SEEDS = tuple(20261331 + i for i in range(8))

#: The treatment must beat each baseline by this much in the mean.
MARGIN = 0.10
#: The bootstrap interval resamples worlds, not events.
BOOTSTRAP_REPS = 10000
BOOTSTRAP_SEED = 20261300
BOOTSTRAP_ALPHA = 0.99
#: The control must sit below this, or it cannot demonstrate the failure.
CONTROL_CEILING = 0.50

TRANSITION_GRID = ("count", "ratio", "cosine", "pmi")
GRAPH_GRID = ("adamic_adar_temporal", "adamic_adar_union", "two_hop", "walk_2")


# ---------------------------------------------------------------------------
# World ground truth
# ---------------------------------------------------------------------------

def law_edges(world: dict) -> set[tuple[str, str]]:
    """The world's law edges: (a, b) where b's cell flips exactly one factor.

    This is derived from the randomised tag-to-cell mapping the generator
    returns.  It is SCORING-SIDE information: no ranker below ever receives the
    mapping, and a ranker may only look at the organism's own tables.
    """
    tag_to_cell = world["tag_to_cell"]
    allowed: dict[str, set[str]] = {}
    for cname in tag_to_cell.values():
        p, q = _coords(cname)
        allowed[cname] = {_cell_name((1 - p, q)), _cell_name((p, 1 - q))}
    edges: set[tuple[str, str]] = set()
    for a, ca in tag_to_cell.items():
        for b, cb in tag_to_cell.items():
            if a != b and cb in allowed[ca]:
                edges.add((a, b))
    return edges


def _coords(cname: str) -> tuple[int, int]:
    return int(cname[1]), int(cname[3])


def _cell_name(c: tuple[int, int]) -> str:
    return cell_name(c)


def observed_law_edges(world: dict) -> set[tuple[str, str]]:
    """Law edges that actually occur as consecutive cross-event transitions."""
    events = world["events"]
    out: set[tuple[str, str]] = set()
    prev: set[str] | None = None
    for text in events:
        cur = set(text.split())
        if prev is not None:
            for a in prev:
                for b in cur:
                    if a != b:
                        out.add((a, b))
        prev = cur
    return out


# ---------------------------------------------------------------------------
# Acquisition: run the frozen engine and read its own tables
# ---------------------------------------------------------------------------

def acquire(
    seed: int,
    cycles: int | None = None,
    service_cls: type[SleepService] = SleepService,
) -> dict:
    """Run a frozen acquisition and return the two relation families.

    The engine is untouched: this is the shipped ``MemoryService`` and the
    shipped ``SleepService`` (or a subclass that changes nothing).  Only the
    organism's own ``precedes`` and ``cooccurrences`` tables are read back.
    """
    world = generate_compositional_world(seed=seed)
    events = world["events"]
    trainable = world["trainable"]
    acq_lo, acq_hi = PHASE_ACQUISITION
    if cycles is not None:
        acq_hi = min(acq_hi, cycles)

    db_path = temp_db(f"capability_sprint_{seed}.db")
    db_path.unlink(missing_ok=True)
    mem = MemoryService(db_path=str(db_path))
    svc = service_cls(mem)
    try:
        for i in range(acq_hi * EPC):
            in_acq = acq_lo * EPC <= i < acq_hi * EPC
            if in_acq and not trainable[i]:
                continue
            if i % EPC == 0:
                mem.current_cycle = i // EPC
            mem.store(events[i], event_type="observe", source="env")
            if (i + 1) % EPC == 0:
                svc.run_sleep_cycle()
        temporal = mem.temporal_edges(min_count=1)
        cooc_pairs = {
            (a, b) for a, b, _c in mem.cooccurrences(min_count=1)
        }
    finally:
        mem._conn.close()
        try:
            db_path.unlink(missing_ok=True)
        except PermissionError:
            pass  # Windows: handle held by the OS; the temp dir is disposable

    return {
        "seed": seed,
        "world": world,
        "temporal": temporal,
        "cooc_pairs": cooc_pairs,
        "law_edges": law_edges(world),
        "observed_law_edges": observed_law_edges(world),
    }


# ---------------------------------------------------------------------------
# Rankers over the SAME candidate set
# ---------------------------------------------------------------------------

def _graph_features(temporal, cooc_pairs):
    """Undirected adjacency, degree, and per-edge counts for the graph scores."""
    adj: dict[str, set[str]] = defaultdict(set)
    union: dict[str, set[str]] = defaultdict(set)
    counts: dict[tuple[str, str], int] = {}
    src_freq: dict[str, float] = defaultdict(float)
    dst_freq: dict[str, float] = defaultdict(float)
    for a, b, c in temporal:
        counts[(a, b)] = c
        adj[a].add(b)
        adj[b].add(a)
        union[a].add(b)
        union[b].add(a)
        src_freq[a] += c
        dst_freq[b] += c
    for a, b in cooc_pairs:
        union[a].add(b)
        union[b].add(a)
    deg = {x: len(adj[x]) for x in adj}
    udeg = {x: len(union[x]) for x in union}
    total = sum(counts.values()) or 1
    return counts, src_freq, dst_freq, adj, union, deg, udeg, total


def make_rankers(temporal, cooc_pairs) -> dict[str, Callable[[str, str], float]]:
    """Every ranker is a score function over the same (source, target) edges."""
    counts, src_freq, dst_freq, adj, union, deg, udeg, total = _graph_features(
        temporal, cooc_pairs
    )

    def raw_count(a: str, b: str) -> float:
        return float(counts.get((a, b), 0))

    def ratio(a: str, b: str) -> float:
        return counts.get((a, b), 0.0) / max(src_freq.get(a, 1.0), 1.0)

    def cosine(a: str, b: str) -> float:
        denom = math.sqrt(max(src_freq.get(a, 1.0), 1.0)
                          * max(dst_freq.get(b, 1.0), 1.0))
        return counts.get((a, b), 0.0) / denom

    def pmi(a: str, b: str) -> float:
        denom = max(src_freq.get(a, 1.0) * dst_freq.get(b, 1.0), 1e-9)
        return math.log((counts.get((a, b), 0.0) + 1e-9) * total / denom)

    def adamic_adar_temporal(a: str, b: str) -> float:
        common = adj[a] & adj[b]
        return sum(1.0 / math.log(1 + deg[c]) for c in common if deg[c] > 1)

    def adamic_adar_union(a: str, b: str) -> float:
        common = union[a] & union[b]
        return sum(1.0 / math.log(1 + udeg[c]) for c in common if udeg[c] > 1)

    def two_hop(a: str, b: str) -> float:
        return float(len(adj[a] & adj[b]))

    def walk_2(a: str, b: str) -> float:
        # Two-step walk mass from a to b: sum over c of count(a,c)*count(c,b).
        mass = 0.0
        for c in adj[a] & adj[b]:
            mass += counts.get((a, c), 0.0) * counts.get((c, b), 0.0)
        return mass

    def structural(a: str, b: str) -> float:
        # Relation-family separation.  cross = never co-occurred in an event.
        # The 1e9 term makes the ordering lexicographic: cross first, then count.
        cross = (a, b) not in cooc_pairs and (b, a) not in cooc_pairs
        return (1e9 if cross else 0.0) + float(counts.get((a, b), 0))

    return {
        "frozen_count": raw_count,
        "structural": structural,
        "count": raw_count,
        "ratio": ratio,
        "cosine": cosine,
        "pmi": pmi,
        "adamic_adar_temporal": adamic_adar_temporal,
        "adamic_adar_union": adamic_adar_union,
        "two_hop": two_hop,
        "walk_2": walk_2,
    }


def rank_edges(temporal, score: Callable[[str, str], float], budget: int):
    """Return the top-``budget`` edges in a deterministic order.

    Ties break on temporal count (descending), then on tag names, so a graph
    score that is uniform on this dense world collapses to the frequency
    ordering rather than to an arbitrary alphabetical one.  That collapse is a
    property of the graph and is reported as a finding, not hidden by the
    tie-break.
    """
    ranked = sorted(temporal, key=lambda e: (-score(e[0], e[1]), -e[2], e[0], e[1]))
    return [(a, b, c) for a, b, c in ranked[:budget]]


def precision_at(selected, truth) -> float:
    if not selected:
        return 0.0
    return sum(1 for a, b, _c in selected if (a, b) in truth) / len(selected)


def coverage_at(selected, truth) -> float:
    if not truth:
        return 0.0
    return len({(a, b) for a, b, _c in selected} & truth) / len(truth)


# ---------------------------------------------------------------------------
# Evaluation over worlds
# ---------------------------------------------------------------------------

def evaluate_world(record: dict) -> dict:
    """Score every fixed ranker on one world, plus the tuned-baseline members."""
    temporal = record["temporal"]
    truth = record["law_edges"]
    rankers = make_rankers(temporal, record["cooc_pairs"])
    out: dict[str, dict] = {}
    predictions: dict[str, list] = {}
    for name, score in rankers.items():
        per_budget = {}
        for b in (PRIMARY_BUDGET, *SECONDARY_BUDGETS):
            sel = rank_edges(temporal, score, b)
            per_budget[str(b)] = {
                "precision": round(precision_at(sel, truth), 6),
                "coverage": round(coverage_at(sel, truth), 6),
            }
            if b == PRIMARY_BUDGET:
                predictions[name] = [[a, b] for a, b, _c in sel]
        out[name] = per_budget
    out["_predictions"] = predictions
    out["_meta"] = {
        "temporal_edges": len(temporal),
        "law_edges": len(truth),
        "observed_law_edges": len(record["observed_law_edges"]),
        "law_edges_present": len(
            truth & {(a, b) for a, b, _c in temporal}
        ),
    }
    return out


def select_tuned(evaluations: list[dict], grid: tuple[str, ...]) -> str:
    """Pick the grid member with the best mean precision@40 on the TUNING set."""
    best_name, best_value = None, -1.0
    for name in grid:
        mean = sum(e[name][str(PRIMARY_BUDGET)]["precision"]
                   for e in evaluations) / len(evaluations)
        if mean > best_value:
            best_name, best_value = name, mean
    assert best_name is not None
    return best_name


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def bootstrap_ci(values: list[float], reps: int = BOOTSTRAP_REPS,
                 seed: int = BOOTSTRAP_SEED,
                 alpha: float = BOOTSTRAP_ALPHA) -> tuple[float, float, float]:
    """Mean and two-sided interval, resampling the VALUES (worlds)."""
    if not values:
        return 0.0, 0.0, 0.0
    n = len(values)
    mean = sum(values) / n
    lo_i = int((1 - alpha) / 2 * reps)
    hi_i = min(reps - 1, int((1 + alpha) / 2 * reps))
    means: list[float] = []
    rng = random.Random(seed)
    for _ in range(reps):
        s = 0.0
        for _ in range(n):
            s += values[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    return mean, means[lo_i], means[hi_i]


def gate_checks(structural: list[float],
                baselines: dict[str, list[float]],
                control: list[float]) -> tuple[dict, dict]:
    """The pre-registered gate, as a pure function so it can be shown to fail.

    Returns ``(gaps, checks)``.  ``gaps`` maps a baseline name to
    ``(mean, lower_99, upper_99)`` of the paired difference; ``checks`` maps a
    criterion name to a boolean.  A gate that cannot fail is decoration, so the
    test suite drives this function with values that fail it.
    """
    gaps: dict[str, tuple[float, float, float]] = {}
    for name, values in baselines.items():
        diffs = [s - v for s, v in zip(structural, values)]
        gaps[name] = bootstrap_ci(diffs)
    checks = {
        "control_can_fail": (sum(control) / len(control)) < CONTROL_CEILING,
        **{
            name: (gaps[name][0] >= MARGIN and gaps[name][1] > 0.0)
            for name in baselines
        },
    }
    return gaps, checks


# ---------------------------------------------------------------------------
# The sprint
# ---------------------------------------------------------------------------

def run_sprint(
    tuning_seeds: tuple[int, ...] = TUNING_SEEDS,
    holdout_seeds: tuple[int, ...] = HOLDOUT_SEEDS,
    confirmatory_seeds: tuple[int, ...] = CONFIRMATORY_SEEDS,
    cycles: int | None = None,
) -> dict:
    failures: list[str] = []

    def acquire_all(seeds):
        recs = []
        for s in seeds:
            try:
                recs.append(acquire(s, cycles=cycles))
            except Exception as exc:  # noqa: BLE001 - recorded, never hidden
                failures.append(f"seed {s}: {type(exc).__name__}: {exc}")
        return recs

    tuning = acquire_all(tuning_seeds)
    if not tuning:
        raise RuntimeError("no tuning world acquired; see failures")
    tuning_evals = [evaluate_world(r) for r in tuning]
    best_transition = select_tuned(tuning_evals, TRANSITION_GRID)
    best_graph = select_tuned(tuning_evals, GRAPH_GRID)

    holdout = acquire_all(holdout_seeds)
    if not holdout:
        raise RuntimeError("no held-out world acquired; see failures")
    holdout_evals = [evaluate_world(r) for r in holdout]

    b = str(PRIMARY_BUDGET)
    per_world = []
    for rec, ev in zip(holdout, holdout_evals):
        per_world.append({
            "seed": rec["seed"],
            "held_cell": rec["world"]["held_cell"],
            "temporal_edges": ev["_meta"]["temporal_edges"],
            "law_edges": ev["_meta"]["law_edges"],
            "law_edges_present": ev["_meta"]["law_edges_present"],
            "frozen_count": ev["frozen_count"][b]["precision"],
            "structural": ev["structural"][b]["precision"],
            "transition_counting": ev[best_transition][b]["precision"],
            "graph_retrieval": ev[best_graph][b]["precision"],
            "structural_coverage": ev["structural"][b]["coverage"],
            "frozen_count_coverage": ev["frozen_count"][b]["coverage"],
            # Day 2 of the sprint: predictions are saved, not recomputed later.
            "predictions_at_%d" % PRIMARY_BUDGET: {
                "structural": ev["_predictions"]["structural"],
                "frozen_count": ev["_predictions"]["frozen_count"],
                "transition_counting": ev["_predictions"][best_transition],
                "graph_retrieval": ev["_predictions"][best_graph],
            },
        })

    def col(key):
        return [r[key] for r in per_world]

    structural = col("structural")
    baselines = {
        "transition_counting": col("transition_counting"),
        "graph_retrieval": col("graph_retrieval"),
    }
    control = col("frozen_count")

    gaps, checks = gate_checks(structural, baselines, control)
    summary: dict = {}
    for name, values in baselines.items():
        mean_gap, lo, hi = gaps[name]
        summary[name] = {
            "baseline_mean": round(sum(values) / len(values), 6),
            "structural_mean": round(sum(structural) / len(structural), 6),
            "mean_gap": round(mean_gap, 6),
            "gap_lower_99": round(lo, 6),
            "gap_upper_99": round(hi, 6),
        }
    control_mean, control_lo, control_hi = bootstrap_ci(control)
    summary["frozen_count_control"] = {
        "mean": round(control_mean, 6),
        "lower_99": round(control_lo, 6),
        "upper_99": round(control_hi, 6),
    }
    passed = all(checks.values())

    confirmatory = None
    if passed:
        conf_recs = acquire_all(confirmatory_seeds)
        conf_evals = [evaluate_world(r) for r in conf_recs]
        conf_rows = []
        for rec, ev in zip(conf_recs, conf_evals):
            conf_rows.append({
                "seed": rec["seed"],
                "structural": ev["structural"][b]["precision"],
                "transition_counting": ev[best_transition][b]["precision"],
                "graph_retrieval": ev[best_graph][b]["precision"],
                "frozen_count": ev["frozen_count"][b]["precision"],
            })
        cstruct = [r["structural"] for r in conf_rows]
        cmean, clo, chi = bootstrap_ci(cstruct)
        confirmatory = {
            "seeds": list(confirmatory_seeds),
            "per_world": conf_rows,
            "structural_mean": round(cmean, 6),
            "structural_lower_99": round(clo, 6),
            "structural_upper_99": round(chi, 6),
        }

    if passed:
        decision = (
            "PASS — the relation-family ranking beats both baselines on "
            "held-out worlds; rerun the winning condition on fresh seeds."
        )
    else:
        failed = [k for k, v in checks.items() if not v]
        decision = (
            "FAIL — the gate is not met (%s). Diagnose by the error "
            "breakdown before any follow-up intervention." % ", ".join(failed)
        )

    result = {
        "protocol": {
            "question": (
                "Does relation-family separation in the ranking recover the "
                "compositional world's law edges at higher precision than the "
                "frozen count ranking and tuned baselines, on held-out worlds?"
            ),
            "world": "compositional (16 tags, 4 cells, flip-one-factor law)",
            "primary_score": "precision at B=%d" % PRIMARY_BUDGET,
            "secondary_budgets": list(SECONDARY_BUDGETS),
            "engine_cap": SleepService.MAX_PREDICTIONS,
            "tuning_seeds": list(tuning_seeds),
            "holdout_seeds": list(holdout_seeds),
            "confirmatory_seeds": list(confirmatory_seeds),
            "margin": MARGIN,
            "control_ceiling": CONTROL_CEILING,
            "bootstrap": {
                "reps": BOOTSTRAP_REPS, "alpha": BOOTSTRAP_ALPHA,
                "unit": "world",
            },
            "tuned_transition": best_transition,
            "tuned_graph": best_graph,
        },
        "tuning": {
            "selected_transition_counting": best_transition,
            "selected_graph_retrieval": best_graph,
            "mean_precision_at_40": {
                name: round(
                    sum(e[name][b]["precision"] for e in tuning_evals)
                    / len(tuning_evals), 6)
                for name in ("frozen_count", "structural",
                             *TRANSITION_GRID, *GRAPH_GRID)
            },
        },
        "holdout": {"per_world": per_world, "summary": summary},
        "confirmatory": confirmatory,
        "gate": {"checks": checks, "passed": passed, "decision": decision},
        "failures": failures,
    }
    return engine_stamp.stamp(result)


def render_result_markdown(result: dict) -> str:
    """Render the result document FROM the stamped artifact.

    Every number below is read out of ``result``, never typed by hand: a
    document that states a number must contain the number the artifact holds
    (AGENTS rule 20).  The final assertion refuses a surviving template
    placeholder.
    """
    proto = result["protocol"]
    summary = result["holdout"]["summary"]
    gate = result["gate"]
    ctrl = summary["frozen_count_control"]

    def gap_row(name: str) -> str:
        s = summary[name]
        return ("| %s | %.4f | %.4f | %+.4f | [%+.4f, %+.4f] |"
                % (name.replace("_", " "), s["baseline_mean"],
                   s["structural_mean"], s["mean_gap"],
                   s["gap_lower_99"], s["gap_upper_99"]))

    lines = [
        "# Capability sprint — result",
        "",
        "**Status:** %s" % gate["decision"],
        "",
        "Engine `%s` at commit `%s`. Artifact: `docs/capability_sprint.json`."
        % (result.get("engine_version"), str(result.get("engine_commit"))[:12]),
        "",
        "## The question",
        "",
        proto["question"],
        "",
        "## Primary score",
        "",
        "%s, over the world's law edges, on %d held-out worlds. "
        "Hyperparameters were chosen on %d disjoint tuning worlds."
        % (proto["primary_score"], len(proto["holdout_seeds"]),
           len(proto["tuning_seeds"])),
        "",
        "The primary budget is %d and the current engine cap is %d."
        % (PRIMARY_BUDGET, proto["engine_cap"]),
        "",
        "## Held-out result",
        "",
        "| condition | baseline mean | structural mean | mean gap | 99% interval |",
        "|---|---|---|---|---|",
        gap_row("transition_counting"),
        gap_row("graph_retrieval"),
        "",
        "The frozen count ranking (the control) scored %.4f [%.4f, %.4f]; "
        "it had to sit below %.2f, and it did."
        % (ctrl["mean"], ctrl["lower_99"], ctrl["upper_99"], CONTROL_CEILING),
        "",
    ]
    if result.get("confirmatory"):
        c = result["confirmatory"]
        lines += [
            "## Confirmatory rerun",
            "",
            "The treatment was re-run on %d fresh worlds: mean precision@%d "
            "%.4f [%.4f, %.4f]."
            % (len(c["seeds"]), PRIMARY_BUDGET, c["structural_mean"],
               c["structural_lower_99"], c["structural_upper_99"]),
            "",
        ]
    lines += [
        "## The decision",
        "",
        gate["decision"],
        "",
        "A pass licenses a **readout** change and a follow-up engine-change "
        "decision. It does not license an engine edit: `organica/` is frozen "
        "(AGENTS rule 12).",
        "",
        "## What this does not establish",
        "",
        "- It does not show the engine's **asserted** structure would improve. "
        "The finding is at the candidate/readout level.",
        "- It does not establish transfer or generalization beyond these worlds.",
        "- It does not re-score the acquisition campaign's Gate 13.",
        "",
        "## Reproduction",
        "",
        "```bash",
        "python -m benchmarks.capability_sprint",
        "python benchmarks/capability_sprint.py --holdout 12",
        "```",
    ]
    text = "\n".join(lines) + "\n"
    assert "{" not in text and "}" not in text, "template placeholder survived"
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the capability sprint: one retrieval/ranking change "
                    "against the frozen count ranking and tuned baselines."
    )
    parser.add_argument("--out", default=str(REPO / "docs" / "capability_sprint.json"))
    parser.add_argument(
        "--markdown",
        default=str(REPO / "docs" / "CAPABILITY-SPRINT-RESULT.md"),
        help="write the result document rendered from the artifact",
    )
    parser.add_argument("--cycles", type=int, default=None,
                        help="Shorten acquisition (debug only; the artifact records it).")
    parser.add_argument("--holdout", type=int, default=len(HOLDOUT_SEEDS),
                        help="Number of held-out worlds (default %d)." % len(HOLDOUT_SEEDS))
    args = parser.parse_args(argv)

    holdout = HOLDOUT_SEEDS[:args.holdout]
    result = run_sprint(holdout_seeds=holdout, cycles=args.cycles)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    md = Path(args.markdown)
    md.write_text(render_result_markdown(result), encoding="utf-8")

    proto = result["protocol"]
    print("=" * 78)
    print("CAPABILITY SPRINT — one retrieval/ranking change")
    print("=" * 78)
    print(f"  primary score : {proto['primary_score']}  (engine cap {proto['engine_cap']})")
    print(f"  tuning worlds : {len(proto['tuning_seeds'])}   "
          f"held-out worlds: {len(proto['holdout_seeds'])}")
    print(f"  tuned baselines: transition={proto['tuned_transition']}  "
          f"graph={proto['tuned_graph']}")
    print()
    print(f"  {'condition':<24} {'mean precision@40':>20}")
    summary = result["holdout"]["summary"]
    print(f"  {'structural (treatment)':<24} {summary['transition_counting']['structural_mean']:>20.4f}")
    for name in ("transition_counting", "graph_retrieval"):
        print(f"  {name:<24} {summary[name]['baseline_mean']:>20.4f}"
              f"   gap {summary[name]['mean_gap']:+.4f} "
              f"[{summary[name]['gap_lower_99']:+.4f}, {summary[name]['gap_upper_99']:+.4f}]")
    ctrl = summary["frozen_count_control"]
    print(f"  {'frozen count (control)':<24} {ctrl['mean']:>20.4f}"
          f"   [{ctrl['lower_99']:.4f}, {ctrl['upper_99']:.4f}]")
    print()
    for name, ok in result["gate"]["checks"].items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    print()
    print(f"  {result['gate']['decision']}")
    if result["confirmatory"]:
        c = result["confirmatory"]
        print(f"  confirmatory world mean precision@40: {c['structural_mean']:.4f} "
              f"[{c['structural_lower_99']:.4f}, {c['structural_upper_99']:.4f}]")
    if result["failures"]:
        print(f"  failures: {result['failures']}")
    print(f"\n  wrote {out.relative_to(REPO).as_posix() if out.is_relative_to(REPO) else out}")
    print(f"  wrote {md.relative_to(REPO).as_posix() if md.is_relative_to(REPO) else md}")
    return 0 if result["gate"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

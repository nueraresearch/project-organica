"""Causal-sufficiency ablation for Organica.

Replaying persisted SQLite state shows procedural fidelity: it shows how the
engine's implemented rule produced the saved structure.  This module tests a
different question: whether a saved structure is load-bearing for the output.

It trains the frozen engine, builds a predictor from its temporal memory, and
then removes one tag's outgoing edges as an intervention.  The change in
held-out prediction is the causal effect of that structure.  A sham
intervention removes an unrelated tag's edges, so a change that is no larger
than the sham is not evidence of causal sufficiency.

The intervention is applied to the predictor, not to the engine.  That keeps
the frozen baseline untouched and makes the comparison a clean
counterfactual.  A full subject-side intervention is the next step and is
described in docs/CAUSAL-SUFFICIENCY-PROTOCOL.md.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from organica.memory import MemoryService  # noqa: E402
from organica.paths import temp_db  # noqa: E402
from organica.sleep import SleepService  # noqa: E402
from benchmarks.acquisition_compositional import (  # noqa: E402
    generate_compositional_world,
    EVENTS_PER_CYCLE,
)
from benchmarks.acquisition_baselines import score  # noqa: E402
from benchmarks.functional_utility_transfer_experiment import (  # noqa: E402
    _train,
)

FAST_CYCLES = 40


def _prob_from_edges(edges: list[tuple[str, str, int]], vocab: list[str],
                     removed: set[str] | None = None) -> Any:
    removed = removed or set()
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for source, target, count in edges:
        if source in removed:
            continue
        counts[source][target] += count

    def prob(u: str, v: str) -> float:
        row = counts.get(u, {})
        total = sum(row.values())
        if total <= 0:
            return 1.0 / len(vocab)
        return row.get(v, 0) / total

    return prob


def run_ablation(seed: int = 20261100, cycles: int = FAST_CYCLES,
                 target_tag: str | None = None) -> dict[str, Any]:
    world = generate_compositional_world(seed=seed, cycles=max(cycles, 40))
    mem, db_path = _train(world, cycles)

    vocab = sorted(set(tag for event in world["events"] for tag in event.split()))
    edges = mem.temporal_edges(min_count=1)

    withheld_indices = [i for i, flag in enumerate(world["withheld"]) if flag]
    contexts = [world["events"][i - 1] for i in withheld_indices if i > 0]
    observations = [world["events"][i] for i in withheld_indices if i > 0]

    if target_tag is None:
        target_tag = vocab[0]
    sham_tag = vocab[1] if len(vocab) > 1 else vocab[0]

    original_prob = _prob_from_edges(edges, vocab, removed=set())
    ablated_prob = _prob_from_edges(edges, vocab, removed={target_tag})
    sham_prob = _prob_from_edges(edges, vocab, removed={sham_tag})

    original = score(original_prob, contexts, observations, set(vocab))
    ablated = score(ablated_prob, contexts, observations, set(vocab))
    sham = score(sham_prob, contexts, observations, set(vocab))

    causal_delta = round(ablated["log_loss"] - original["log_loss"], 6)
    sham_delta = round(sham["log_loss"] - original["log_loss"], 6)

    mem.close()

    return {
        "ok": True,
        "seed": seed,
        "cycles": cycles,
        "database": str(db_path),
        "target_tag": target_tag,
        "sham_tag": sham_tag,
        "n_test_events": len(contexts),
        "original_log_loss": original["log_loss"],
        "ablated_log_loss": ablated["log_loss"],
        "sham_log_loss": sham["log_loss"],
        "causal_delta": causal_delta,
        "sham_delta": sham_delta,
        "structure_load_bearing": causal_delta > sham_delta,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261100)
    parser.add_argument("--cycles", type=int, default=FAST_CYCLES)
    parser.add_argument("--target-tag", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result = run_ablation(seed=args.seed, cycles=args.cycles,
                          target_tag=args.target_tag)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("causal-sufficiency ablation: %s" % ("ok" if result["ok"] else "failed"))
        print("target tag: %s" % result["target_tag"])
        print("causal delta: %s" % result["causal_delta"])
        print("sham delta: %s" % result["sham_delta"])
        print("structure load-bearing: %s" % result["structure_load_bearing"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

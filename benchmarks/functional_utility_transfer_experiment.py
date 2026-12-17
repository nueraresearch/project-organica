"""Functional-utility and transfer experiment for Organica.

This is the smallest runnable form of the question "does Organica's learned
structure improve a held-out prediction task, and does it transfer to a
withheld combination?"  It trains the frozen engine on the compositional
world, builds a predictor from the organism's persisted temporal memory, and
compares it with a tuned count baseline on the withheld and transfer events.

It does not change any engine file.  It uses a scratch database only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from organica.memory import MemoryService  # noqa: E402
from organica.paths import temp_db  # noqa: E402
from organica.sleep import SleepService  # noqa: E402
from benchmarks.acquisition_compositional import (  # noqa: E402
    generate_compositional_world,
    make_ceiling,
    PHASE_ACQUISITION,
    PHASE_TRANSFER,
    EVENTS_PER_CYCLE,
)
from benchmarks.acquisition_baselines import (  # noqa: E402
    BIGRAM_GRID,
    fit_bigram,
    score,
)
from benchmarks.acquisition_runner import (  # noqa: E402
    CALIBRATED_ORGANICA_ALPHA,
    make_organica_backoff,
)

FAST_CYCLES = 40
FULL_CYCLES = PHASE_TRANSFER[1]
TUNE_CYCLES = 15
SUCCESS_MARGIN = 0.05
DIFFICULTY_HEADROOM = 0.05
EXPECTED_POSITIVE_RATE = 2 / 16


def _make_scratch_db(prefix: str) -> Path:
    path = temp_db(f"{prefix}_{os.getpid()}.db")
    if path.resolve() == Path("memory.db").resolve():
        raise RuntimeError("refusing to use the live database")
    return path


def _tags(event: Any) -> list[str]:
    return event.split() if isinstance(event, str) else list(event)


def _train(world: dict, cycles: int) -> tuple[MemoryService, Path]:
    events = world["events"]
    trainable = world["trainable"]
    db_path = _make_scratch_db("functional_utility")
    mem = MemoryService(str(db_path))
    sleep = SleepService(mem)
    formation_cycles = min(cycles, PHASE_ACQUISITION[1])
    for cycle in range(formation_cycles):
        mem.current_cycle = cycle
        for j in range(EVENTS_PER_CYCLE):
            idx = cycle * EVENTS_PER_CYCLE + j
            if idx >= len(events):
                break
            if not trainable[idx]:
                continue
            mem.store(events[idx], event_type="observe", source="env")
        sleep.run_sleep_cycle()
    return mem, db_path


def _base_rates(rows: list[str], vocab: list[str]) -> dict[str, float]:
    counts: Counter[str] = Counter()
    for row in rows:
        counts.update(row.split())
    total = sum(counts.values()) or 1
    return {tag: counts.get(tag, 0) / total for tag in vocab}


def _organica_prob(mem: MemoryService, vocab: list[str],
                   base_rates: dict[str, float]) -> Any:
    rows: dict[str, dict[str, int]] = defaultdict(dict)
    for source, target, count in mem.temporal_edges(min_count=1):
        rows[source][target] = rows[source].get(target, 0) + count
    return make_organica_backoff(rows, base_rates,
                                 CALIBRATED_ORGANICA_ALPHA)


def _tuned_bigram(rows: list[str], vocab: list[str]) -> tuple[Any, dict[str, Any]]:
    if not rows:
        raise ValueError("no formation rows")
    tail = TUNE_CYCLES * EVENTS_PER_CYCLE
    tune_rows = rows[-tail:] if len(rows) > tail else rows
    fit_rows = rows[:-tail] if len(rows) > tail else rows
    if len(tune_rows) < 2:
        tune_rows = rows
    tune_ctx = [_tags(row) for row in tune_rows[:-1]]
    tune_obs = [_tags(row) for row in tune_rows[1:]]
    best = None
    for alpha, half_life, window in BIGRAM_GRID:
        prob = fit_bigram(fit_rows, vocab, alpha, half_life, window)
        result = score(prob, tune_ctx, tune_obs, set(vocab))
        if best is None or result["log_loss"] < best[0]:
            best = (result["log_loss"], (alpha, half_life, window))
    alpha, half_life, window = best[1]
    prob = fit_bigram(rows, vocab, alpha, half_life, window)
    info = {
        "family": "bigram",
        "config": {"alpha": alpha, "half_life": half_life, "window": window},
        "tuning_log_loss": best[0],
    }
    return prob, info


def _indices(world: dict, start_cycle: int, end_cycle: int) -> list[int]:
    events_per_cycle = world["config"]["events_per_cycle"]
    start = start_cycle * events_per_cycle
    end = min(end_cycle * events_per_cycle, len(world["events"]))
    return list(range(start + 1, end))


def _evaluate(prob, contexts: list[Any], observations: list[Any],
              vocab: list[str]) -> dict[str, Any]:
    if not contexts:
        return {"log_loss": None, "brier": None, "n": 0}
    ctx = [_tags(context) for context in contexts]
    obs = [_tags(observation) for observation in observations]
    result = score(prob, ctx, obs, set(vocab))
    return {
        "log_loss": result["log_loss"],
        "brier": result["brier"],
        "n": len(contexts),
    }


def _label_balance(contexts: list[Any], observations: list[Any],
                   vocab: list[str]) -> dict[str, Any]:
    vocab_set = set(vocab)
    positive = negative = 0
    for context, observation in zip(contexts, observations):
        truth = set(_tags(observation)) & vocab_set
        for source in _tags(context):
            for target in vocab:
                y = int(target in truth and target != source)
                positive += y
                negative += 1 - y
    cells = positive + negative
    return {
        "n_pairs": len(contexts),
        "n_cells": cells,
        "n_positive": positive,
        "n_negative": negative,
        "positive_rate": round(positive / cells, 6) if cells else None,
        "expected_positive_rate": round(EXPECTED_POSITIVE_RATE, 6),
    }


def _tag_balance(observations: list[Any], vocab: list[str]) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    for observation in observations:
        counts.update(_tags(observation))
    values = [counts.get(tag, 0) for tag in vocab]
    return {
        "vocab_size": len(vocab),
        "distinct_tags_observed": sum(1 for value in values if value > 0),
        "min_count": min(values) if values else 0,
        "max_count": max(values) if values else 0,
        "mean_count": round(sum(values) / len(values), 6) if values else 0,
    }


def _difficulty(ceiling: dict[str, Any], baseline: dict[str, Any]) -> dict[str, Any]:
    if ceiling["log_loss"] is None or baseline["log_loss"] is None:
        return {"ceiling_log_loss": None, "baseline_log_loss": None,
                "headroom_log_loss": None, "gate": DIFFICULTY_HEADROOM,
                "discriminative": False}
    headroom = round(baseline["log_loss"] - ceiling["log_loss"], 6)
    return {
        "ceiling_log_loss": ceiling["log_loss"],
        "baseline_log_loss": baseline["log_loss"],
        "headroom_log_loss": headroom,
        "gate": DIFFICULTY_HEADROOM,
        "discriminative": headroom >= DIFFICULTY_HEADROOM,
    }


def _margin(organica: dict[str, Any], baseline: dict[str, Any]) -> float | None:
    if organica["log_loss"] is None or baseline["log_loss"] is None:
        return None
    return round(baseline["log_loss"] - organica["log_loss"], 6)


def run_experiment(seed: int = 20261100, cycles: int = FULL_CYCLES) -> dict[str, Any]:
    world_cycles = max(cycles, FAST_CYCLES)
    world = generate_compositional_world(seed=seed, cycles=world_cycles)
    mem, db_path = _train(world, cycles)
    formation_cycles = min(cycles, PHASE_ACQUISITION[1])
    formation_end = formation_cycles * EVENTS_PER_CYCLE
    formation_rows = [world["events"][i] for i in range(formation_end)
                      if world["trainable"][i]]

    vocab = sorted(set(tag for event in world["events"] for tag in event.split()))
    base_rates = _base_rates(formation_rows, vocab)
    baseline_prob, baseline_info = _tuned_bigram(formation_rows, vocab)
    organica_prob = _organica_prob(mem, vocab, base_rates)
    ceiling_prob = make_ceiling(world, 0)

    withheld_indices = [i for i, flag in enumerate(world["withheld"]) if flag]
    withheld_contexts = [world["events"][i - 1] for i in withheld_indices if i > 0]
    withheld_observations = [world["events"][i] for i in withheld_indices if i > 0]

    organica_withheld = _evaluate(organica_prob, withheld_contexts,
                                  withheld_observations, vocab)
    baseline_withheld = _evaluate(baseline_prob, withheld_contexts,
                                  withheld_observations, vocab)
    ceiling_withheld = _evaluate(ceiling_prob, withheld_contexts,
                                 withheld_observations, vocab)

    transfer_start, transfer_end = PHASE_TRANSFER
    transfer_indices = _indices(world, transfer_start, min(transfer_end, cycles))
    transfer_contexts = [world["events"][i - 1] for i in transfer_indices]
    transfer_observations = [world["events"][i] for i in transfer_indices]
    organica_transfer = _evaluate(organica_prob, transfer_contexts,
                                  transfer_observations, vocab)
    baseline_transfer = _evaluate(baseline_prob, transfer_contexts,
                                  transfer_observations, vocab)
    ceiling_transfer = _evaluate(ceiling_prob, transfer_contexts,
                                 transfer_observations, vocab)

    withheld_margin = _margin(organica_withheld, baseline_withheld)
    transfer_margin = _margin(organica_transfer, baseline_transfer)

    mem.close()

    return {
        "ok": True,
        "seed": seed,
        "cycles": cycles,
        "world_cycles": world_cycles,
        "formation_cycles": formation_cycles,
        "database": str(db_path),
        "vocabulary_size": len(vocab),
        "baseline": baseline_info,
        "success_threshold": SUCCESS_MARGIN,
        "difficulty_headroom_gate": DIFFICULTY_HEADROOM,
        "withheld": {
            "organica": organica_withheld,
            "baseline": baseline_withheld,
            "ceiling": ceiling_withheld,
            "margin_baseline_minus_organica": withheld_margin,
            "difficulty": _difficulty(ceiling_withheld, baseline_withheld),
            "label_balance": _label_balance(withheld_contexts,
                                            withheld_observations, vocab),
            "tag_balance": _tag_balance(withheld_observations, vocab),
            "available": bool(withheld_contexts),
        },
        "transfer": {
            "organica": organica_transfer,
            "baseline": baseline_transfer,
            "ceiling": ceiling_transfer,
            "margin_baseline_minus_organica": transfer_margin,
            "difficulty": _difficulty(ceiling_transfer, baseline_transfer),
            "label_balance": _label_balance(transfer_contexts,
                                            transfer_observations, vocab),
            "tag_balance": _tag_balance(transfer_observations, vocab),
            "available": bool(transfer_indices),
        },
        "organica_better_on_withheld": (
            withheld_margin is not None and withheld_margin > 0),
        "organica_better_on_transfer": (
            transfer_margin is not None and transfer_margin > 0),
        "success": (
            withheld_margin is not None and transfer_margin is not None
            and withheld_margin >= SUCCESS_MARGIN
            and transfer_margin >= SUCCESS_MARGIN),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261100)
    parser.add_argument("--cycles", type=int, default=FULL_CYCLES)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result = run_experiment(seed=args.seed, cycles=args.cycles)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("functional utility experiment: %s" % ("ok" if result["ok"] else "failed"))
        print("formation cycles: %s" % result["formation_cycles"])
        print("withheld margin (baseline - Organica): %s"
              % result["withheld"]["margin_baseline_minus_organica"])
        print("withheld difficulty headroom: %s"
              % result["withheld"]["difficulty"]["headroom_log_loss"])
        print("transfer available: %s" % result["transfer"]["available"])
        if result["transfer"]["available"]:
            print("transfer margin (baseline - Organica): %s"
                  % result["transfer"]["margin_baseline_minus_organica"])
            print("transfer difficulty headroom: %s"
                  % result["transfer"]["difficulty"]["headroom_log_loss"])
        print("success threshold: %s" % result["success_threshold"])
        print("success: %s" % result["success"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

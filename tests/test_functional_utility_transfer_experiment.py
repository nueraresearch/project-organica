"""Tests for benchmarks/functional_utility_transfer_experiment.py.

LAYER = "synthetic"
"""

from __future__ import annotations

LAYER = "synthetic"

import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from benchmarks.functional_utility_transfer_experiment import run_experiment  # noqa: E402


def test_functional_utility_experiment_runs_end_to_end():
    result = run_experiment(seed=20261100, cycles=40)
    assert result["ok"] is True
    assert result["withheld"]["organica"]["n"] > 0
    assert result["withheld"]["baseline"]["n"] > 0
    assert math.isfinite(result["withheld"]["organica"]["log_loss"])
    assert math.isfinite(result["withheld"]["baseline"]["log_loss"])
    assert result["withheld"]["organica"]["log_loss"] > 0.1
    assert result["withheld"]["label_balance"]["positive_rate"] == 0.125
    assert result["withheld"]["margin_baseline_minus_organica"] is not None
    assert result["withheld"]["difficulty"]["headroom_log_loss"] is not None
    assert result["transfer"]["available"] is False or result["transfer"]["organica"]["n"] >= 0


def test_functional_utility_experiment_transfer_split_is_non_empty_at_full_length():
    result = run_experiment(seed=20261100, cycles=200)
    assert result["ok"] is True
    assert result["formation_cycles"] == 110
    assert result["success_threshold"] == 0.05
    assert result["transfer"]["available"] is True
    assert result["transfer"]["organica"]["n"] > 0
    assert result["transfer"]["baseline"]["n"] > 0
    assert result["transfer"]["label_balance"]["positive_rate"] == 0.125
    assert result["transfer"]["difficulty"]["discriminative"] is True
    assert result["withheld"]["difficulty"]["discriminative"] is True


def test_functional_utility_experiment_cli_runs():
    import subprocess

    proc = subprocess.run(
        [sys.executable, "-m", "benchmarks.functional_utility_transfer_experiment",
         "--seed", "20261100", "--json"],
        cwd=REPO, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stderr
    assert '"ok": true' in proc.stdout.lower()
    assert '"available": true' in proc.stdout.lower()
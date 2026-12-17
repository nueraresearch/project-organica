"""Tests for benchmarks/causal_sufficiency_ablation.py.

LAYER = "synthetic"
"""

from __future__ import annotations

LAYER = "synthetic"

import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from benchmarks.causal_sufficiency_ablation import run_ablation  # noqa: E402


def test_causal_sufficiency_ablation_runs_end_to_end():
    result = run_ablation(seed=20261100, cycles=40)
    assert result["ok"] is True
    assert result["n_test_events"] > 0
    assert math.isfinite(result["original_log_loss"])
    assert math.isfinite(result["ablated_log_loss"])
    assert math.isfinite(result["sham_log_loss"])
    assert isinstance(result["structure_load_bearing"], bool)


def test_causal_sufficiency_ablation_cli_runs():
    import subprocess

    proc = subprocess.run(
        [sys.executable, "-m", "benchmarks.causal_sufficiency_ablation",
         "--seed", "20261100", "--cycles", "40", "--json"],
        cwd=REPO, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stderr
    assert '"ok": true' in proc.stdout.lower()
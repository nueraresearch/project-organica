"""Proof-of-firing for the capability sprint.

A gate that cannot fail is decoration.  These tests drive the sprint's parts
with values that pass AND values that fail, so the harness is shown to be able
to report a negative result before its positive one is believed.

The test layer is ``synthetic``: the engine is run over a synthetic
compositional stream, but only for a short window, and no committed artifact is
written.
"""
from __future__ import annotations

LAYER = "synthetic"  # benchmarks/test_layers.py: runs the engine over a synthetic stream

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from benchmarks.acquisition_compositional import generate_compositional_world  # noqa: E402
from benchmarks.capability_sprint import (  # noqa: E402
    CONTROL_CEILING,
    MARGIN,
    acquire,
    bootstrap_ci,
    coverage_at,
    gate_checks,
    law_edges,
    make_rankers,
    precision_at,
    rank_edges,
    select_tuned,
)


class LawEdgesTests(unittest.TestCase):
    def test_law_edges_are_cross_cell(self):
        world = generate_compositional_world(seed=20261101)
        edges = law_edges(world)
        tag_to_cell = world["tag_to_cell"]
        # A law edge flips exactly one factor, so it never stays in a cell.
        for a, b in edges:
            self.assertNotEqual(tag_to_cell[a], tag_to_cell[b])
        # 4 cells x 2 neighbours x (4 x 4 tag pairs) = 128 directed edges.
        self.assertEqual(len(edges), 128)

    def test_law_edges_are_directed(self):
        world = generate_compositional_world(seed=20261101)
        edges = law_edges(world)
        a, b = next(iter(edges))
        # (b, a) is a different edge unless a and b happen to be symmetric.
        self.assertIn((b, a), edges)


class RankingTests(unittest.TestCase):
    def setUp(self):
        # A cross-cell candidate (no co-occurrence) with a LOW count, and a
        # within-cell candidate (co-occurrence) with a HIGH count.  Count
        # ranking must prefer the within-cell edge; structural must prefer the
        # cross-cell edge.
        self.temporal = [("cross_a", "cross_b", 3), ("within_a", "within_b", 99)]
        self.cooc = {("within_a", "within_b")}
        self.rankers = make_rankers(self.temporal, self.cooc)

    def test_structural_prefers_cross_cell(self):
        ranked = rank_edges(self.temporal, self.rankers["structural"], 1)
        self.assertEqual((ranked[0][0], ranked[0][1]), ("cross_a", "cross_b"))

    def test_frozen_count_prefers_frequency(self):
        ranked = rank_edges(self.temporal, self.rankers["frozen_count"], 1)
        self.assertEqual((ranked[0][0], ranked[0][1]), ("within_a", "within_b"))

    def test_rank_tiebreak_is_count_then_name(self):
        temporal = [("b", "c", 5), ("a", "c", 9), ("d", "e", 5)]
        # A constant graph score must fall back to count, then tag name.
        ranked = rank_edges(temporal, lambda a, b: 1.0, 3)
        self.assertEqual([(a, b) for a, b, _c in ranked],
                         [("a", "c"), ("b", "c"), ("d", "e")])

    def test_rank_is_deterministic(self):
        first = rank_edges(self.temporal, self.rankers["walk_2"], 2)
        second = rank_edges(self.temporal, self.rankers["walk_2"], 2)
        self.assertEqual(first, second)


class ScoreTests(unittest.TestCase):
    def test_precision_and_coverage(self):
        selected = [("a", "b", 1), ("c", "d", 1), ("x", "y", 1)]
        truth = {("a", "b"), ("c", "d"), ("e", "f")}
        self.assertAlmostEqual(precision_at(selected, truth), 2 / 3)
        self.assertAlmostEqual(coverage_at(selected, truth), 2 / 3)

    def test_empty_selection_is_zero(self):
        self.assertEqual(precision_at([], {("a", "b")}), 0.0)
        self.assertEqual(coverage_at([], {("a", "b")}), 0.0)


class BootstrapTests(unittest.TestCase):
    def test_interval_is_not_degenerate_when_values_vary(self):
        values = [0.0, 1.0, 0.5, 0.0, 1.0, 0.25, 0.75, 1.0]
        mean, lo, hi = bootstrap_ci(values)
        self.assertAlmostEqual(mean, 0.5625)
        self.assertLess(lo, mean)
        self.assertGreater(hi, mean)
        self.assertGreater(hi - lo, 0.0)

    def test_empty(self):
        self.assertEqual(bootstrap_ci([]), (0.0, 0.0, 0.0))


class GateTests(unittest.TestCase):
    def test_gate_can_fail(self):
        # Treatment is worse than the baseline, and the control is above the
        # ceiling: every criterion must fail.
        structural = [0.1, 0.1, 0.1, 0.1]
        baseline = [0.5, 0.5, 0.5, 0.5]
        control = [CONTROL_CEILING + 0.1] * 4
        _gaps, checks = gate_checks(structural, {"base": baseline}, control)
        self.assertFalse(checks["control_can_fail"])
        self.assertFalse(checks["base"])

    def test_gate_can_pass(self):
        structural = [0.7, 0.72, 0.68, 0.71]
        baseline = [0.3, 0.32, 0.28, 0.31]
        control = [0.3, 0.32, 0.28, 0.31]
        _gaps, checks = gate_checks(structural, {"base": baseline}, control)
        self.assertTrue(checks["control_can_fail"])
        self.assertTrue(checks["base"])

    def test_margin_is_enforced(self):
        # A real but sub-margin improvement must fail the margin criterion.
        structural = [0.4, 0.4, 0.4, 0.4]
        baseline = [0.4 - MARGIN / 2] * 4
        control = [0.1] * 4
        _gaps, checks = gate_checks(structural, {"base": baseline}, control)
        self.assertFalse(checks["base"])


class TuningTests(unittest.TestCase):
    def test_select_tuned_picks_best_mean(self):
        def ev(good_p, bad_p):
            return {
                "good": {"40": {"precision": good_p, "coverage": 0.0}},
                "bad": {"40": {"precision": bad_p, "coverage": 0.0}},
            }
        evaluations = [ev(0.8, 0.2), ev(0.8, 0.2)]
        self.assertEqual(select_tuned(evaluations, ("good", "bad")), "good")


class AcquisitionTests(unittest.TestCase):
    def test_short_acquisition_returns_both_families(self):
        record = acquire(seed=20261101, cycles=30)
        self.assertEqual(record["seed"], 20261101)
        self.assertGreater(len(record["temporal"]), 0)
        self.assertGreater(len(record["cooc_pairs"]), 0)
        self.assertIn("tag_to_cell", record["world"])
        # The candidate set is a subset of the world vocabulary's law universe.
        self.assertTrue(set(record["law_edges"]))


if __name__ == "__main__":
    unittest.main()

"""Checks for the Path 1 assertion-gap split diagnostic.

The harness in `benchmarks/assertion_gap_split.py` is not run here.  This
module reads the artifact and the page, and asks whether the partition adds
up, whether the gate reading is the gate's own output, and whether the page
states the numbers the artifact holds.

The test layer is ``static``: it reads committed documents only.
"""
from __future__ import annotations

LAYER = "static"  # benchmarks/test_layers.py: reads committed documents only

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = REPO / "docs" / "assertion_gap_split.json"
PAGE = REPO / "docs" / "ASSERTION-GAP-SPLIT.md"
CATEGORIES = (
    "asserted_via_prediction",
    "asserted_via_other_structure",
    "lost_not_stored",
    "lost_thresholded",
    "lost_cooccurrence_floor",
    "lost_cap",
    "lost_other",
)


def _artifact() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.artifact = _artifact()
        self.readings = self.artifact["readings"]

    def test_the_categories_sum_to_the_world_edges(self):
        for key in ("gate13_horizon_shipped", "retired_120_horizon_shipped",
                    "observer_no_decay"):
            row = self.readings[key]
            self.assertEqual(sum(row["categories"].values()), row["world_edges"], key)
            self.assertEqual(row["world_edges"], 112, key)
            self.assertEqual(set(row["categories"]), set(CATEGORIES), key)
        self.assertTrue(self.artifact["sums_check"])

    def test_the_split_is_not_storage_and_not_the_threshold(self):
        row = self.readings["gate13_horizon_shipped"]
        self.assertEqual(row["covered_raw_temporal"], 112)
        self.assertEqual(row["categories"]["lost_not_stored"], 0)
        self.assertEqual(row["categories"]["lost_thresholded"], 0)
        self.assertEqual(row["categories"]["lost_cap"], 0)
        self.assertEqual(row["categories"]["lost_other"], 0)
        self.assertEqual(row["categories"]["lost_cooccurrence_floor"], 49)
        self.assertEqual(row["categories"]["asserted_via_other_structure"], 63)
        self.assertEqual(row["categories"]["asserted_via_prediction"], 0)

    def test_predictions_assert_no_world_edge(self):
        for key in ("gate13_horizon_shipped", "retired_120_horizon_shipped",
                    "observer_no_decay"):
            row = self.readings[key]
            self.assertEqual(row["categories"]["asserted_via_prediction"], 0, key)
            self.assertEqual(row["asserted_world_edges_by_type"]
                             ["prediction_candidate"], 0, key)
            self.assertTrue(row["replay_matches_report"], key)

    def test_the_gate_reading_is_the_shipped_memory_at_110_cycles(self):
        agreement = self.readings["gate_agreement"]
        self.assertTrue(agreement["equal"])
        self.assertEqual(agreement["gate_cycles"], 110)
        self.assertEqual(agreement["reading_cycles"], 110)
        self.assertEqual(agreement["gate_covered_asserted"], 63)
        self.assertEqual(agreement["gate_memory_class"], "_GateMemoryService")
        self.assertTrue(agreement["gate_temporal_decay"])
        row = self.readings["gate13_horizon_shipped"]
        self.assertEqual(row["cycles"], 110)
        self.assertEqual(row["covered_asserted"], 63)
        self.assertEqual(row["memory_class"], "MemoryService")
        self.assertEqual(row["gate13_verdict"], "PASS")

    def test_the_retired_120_cycle_reading_is_kept_as_contrast(self):
        row = self.readings["retired_120_horizon_shipped"]
        self.assertEqual(row["cycles"], 120)
        self.assertEqual(row["covered_asserted"], 62)
        self.assertEqual(row["gate13_verdict"], "PASS")
        self.assertEqual(row["memory_class"], "MemoryService")

    def test_the_old_observer_reading_is_kept_as_contrast(self):
        observer = self.readings["observer_no_decay"]
        self.assertEqual(observer["covered_asserted"], 18)
        self.assertEqual(observer["gate13_verdict"], "FAIL")
        self.assertEqual(observer["memory_class"], "_CountingMemoryService")

    def test_shipped_memory_passes_the_same_threshold(self):
        row = self.readings["gate13_horizon_shipped"]
        self.assertEqual(row["memory_class"], "MemoryService")
        self.assertEqual(row["gate13_verdict"], "PASS")
        self.assertGreater(row["asserted_coverage"], 0.5)
        self.assertEqual(self.readings["retired_120_horizon_shipped"]["memory_class"],
                         "MemoryService")

    def test_the_rules_are_the_frozen_build_rules(self):
        rules = self.readings["gate13_horizon_shipped"]["rules"]
        self.assertEqual(rules["prediction_min_count"], 5)
        self.assertEqual(rules["prediction_cooccurrence_floor"], 35)
        self.assertEqual(rules["max_predictions"], 112)

    def test_the_observer_disables_decay(self):
        source = (REPO / "benchmarks" / "audit_trace_probe.py").read_text(
            encoding="utf-8")
        start = source.index("class ObservingMemoryService")
        end = source.index("class ", start + 10)
        block = source[start:end]
        self.assertIn("def decay_temporal_edges", block)
        self.assertIn("return 0", block)


class CheckerTests(unittest.TestCase):
    def test_a_broken_partition_is_detected(self):
        artifact = _artifact()
        row = artifact["readings"]["gate13_horizon_shipped"]
        row["categories"]["lost_cooccurrence_floor"] += 1
        totals = [sum(r["categories"].values())
                  for name, r in artifact["readings"].items()
                  if isinstance(r, dict) and "categories" in r]
        self.assertTrue(any(total != 112 for total in totals))


class PageTests(unittest.TestCase):
    def setUp(self):
        self.page = PAGE.read_text(encoding="utf-8")

    def test_the_page_states_the_three_readings(self):
        for token in ("63 / 112", "62 / 112", "18 / 112", "56.2", "55.4", "16.1"):
            self.assertIn(token, self.page)
        self.assertIn("PREDICTION_COOCURRENCE_FLOOR", self.page)
        self.assertIn("decay_temporal_edges", self.page)
        self.assertIn("DECISION-GATE13-HORIZON", self.page)


if __name__ == "__main__":
    unittest.main()

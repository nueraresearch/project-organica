"""Checks for the Gate 13 re-measurement under DECISION-GATE13-MEMORY.

Static: reads the artifacts and the documents only.  Asks whether the six rows
sum to the world-edge count, whether the summary matches the rows, whether the
decision record and the rules agree, and whether the page states the numbers.

LAYER: static.
"""
from __future__ import annotations

LAYER = "static"  # benchmarks/test_layers.py: reads committed documents only

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = REPO / "docs" / "gate13_diagnostic_seeds.json"
PAGE = REPO / "docs" / "GATE13-REMEASURE.md"
DECISION = REPO / "docs" / "DECISION-GATE13-MEMORY.md"
SEEDS = [20261100 + i for i in range(6)]


def _artifact() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.artifact = _artifact()
        self.rows = self.artifact["rows"]
        self.summary = self.artifact["summary"]

    def test_the_six_diagnostic_seeds_are_measured(self):
        self.assertEqual([row["seed"] for row in self.rows], SEEDS)
        self.assertEqual(self.artifact["decision"],
                         "docs/DECISION-GATE13-MEMORY.md")
        self.assertTrue(DECISION.exists())

    def test_every_split_sums_to_the_world_edges(self):
        self.assertEqual(self.summary["world_edges"], 112)
        for row in self.rows:
            self.assertEqual(sum(row["split"].values()), 112, row["seed"])

    def test_the_summary_matches_the_rows(self):
        self.assertEqual(self.summary["gate_pass_shipped"],
                         sum(1 for r in self.rows if r["gate_verdict"] == "PASS"))
        self.assertEqual(self.summary["gate_pass_observer"],
                         sum(1 for r in self.rows if r["observer_verdict"] == "PASS"))
        self.assertEqual(self.summary["acquisition_pass_shipped"],
                         sum(1 for r in self.rows
                             if r["acquisition_verdict"] == "PASS"))
        self.assertEqual(self.summary["asserted_via_prediction_total"],
                         sum(r["split"]["asserted_via_prediction"] for r in self.rows))
        self.assertTrue(self.summary["all_gate_agreement"])
        self.assertTrue(self.summary["all_sums_ok"])

    def test_the_measured_summary_under_the_adopted_rule(self):
        self.assertEqual(self.summary["gate_pass_shipped"], 5)
        self.assertEqual(self.summary["acquisition_pass_shipped"], 5)
        self.assertEqual(self.summary["gate_pass_observer"], 0)
        self.assertEqual(self.summary["asserted_via_prediction_total"], 0)

    def test_predictions_assert_no_world_edge_and_storage_is_complete(self):
        for row in self.rows:
            self.assertEqual(row["split"]["asserted_via_prediction"], 0, row["seed"])
            self.assertEqual(row["split"]["lost_not_stored"], 0, row["seed"])
            self.assertEqual(row["split"]["lost_thresholded"], 0, row["seed"])
            self.assertEqual(row["split"]["lost_cap"], 0, row["seed"])
            self.assertEqual(row["split"]["lost_other"], 0, row["seed"])
            self.assertGreater(row["split"]["lost_cooccurrence_floor"], 0, row["seed"])
            self.assertEqual(sum(row["asserted_by_type"].values()) > 0, True)

    def test_the_rules_name_the_shipped_memory(self):
        rules = self.artifact["rules"]
        self.assertIn("shipped MemoryService", rules["gate13_memory"])
        self.assertIn("temporal decay on", rules["gate13_memory"])
        self.assertEqual(rules["gate13_threshold"], 0.5)
        self.assertEqual(rules["prediction_min_count"], 5)
        self.assertEqual(rules["prediction_cooccurrence_floor"], 35)
        self.assertEqual(rules["max_predictions"], 112)

    def test_a_broken_split_is_detected(self):
        mutated = json.loads(json.dumps(self.artifact))
        mutated["rows"][0]["split"]["lost_cooccurrence_floor"] += 1
        broken = [r["seed"] for r in mutated["rows"]
                  if sum(r["split"].values()) != 112]
        self.assertEqual(broken, [SEEDS[0]])


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.decision = DECISION.read_text(encoding="utf-8")
        self.page = PAGE.read_text(encoding="utf-8")

    def test_the_decision_names_the_rule_and_the_alternatives(self):
        self.assertIn("Gate 13 runs on the shipped engine's memory, with temporal decay on.",
                      self.decision)
        self.assertIn("Keep the observer's no-op decay in Gate 13", self.decision)
        self.assertIn("_GateMemoryService", self.decision)
        self.assertIn("DECISION-GATE13-MEMORY", self.page)

    def test_the_decision_records_the_six_seed_result(self):
        self.assertIn("5 / 6 pass", self.decision)
        self.assertIn("0 / 6 pass", self.decision)
        self.assertIn("20261100", self.decision)
        self.assertIn("20261105", self.decision)

    def test_the_harness_uses_the_gate_memory_service(self):
        source = (REPO / "benchmarks" / "acquisition_harness.py").read_text(
            encoding="utf-8")
        start = source.index("def gate_acquisition_sufficiency")
        end = source.index("def gate_scratch_only", start)
        block = source[start:end]
        self.assertIn("_GateMemoryService(str(db_path))", block)
        self.assertNotIn("_CountingMemoryService(str(db_path))", block)


if __name__ == "__main__":
    unittest.main()

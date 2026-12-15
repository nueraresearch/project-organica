"""Checks for the S3 experiment-result channel test.

The harness in `benchmarks/p3_result_channel.py` is not run here.  This module
reads the artifact it wrote and asks whether the artifact says what its own
cells say: the label follows from the three intervals and the floor, the
reachability fact matches the stored row counts, the endpoint is the belief
count, and the frozen decision rule can fail when a cell moves.

The test layer is ``static``: it reads committed documents only.
"""
from __future__ import annotations

LAYER = "static"  # benchmarks/test_layers.py: reads committed documents only

import hashlib
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = REPO / "docs" / "p3_result_channel.json"
DOC = REPO / "docs" / "P3-RESULT-CHANNEL.md"
PREREG = REPO / "docs" / "P3-RESULT-CHANNEL-PREREGISTRATION.md"

REFERENCE = "NO_QUESTIONS"
LIVE = "NO_QUESTIONS_EXECUTES"
STORE_ARM = "NO_QUESTIONS_EXECUTES_NO_EVENTS"
PROMOTION_ARM = "NO_QUESTIONS_EXECUTES_NO_PROMOTION"
ARMS = (REFERENCE, LIVE, STORE_ARM, PROMOTION_ARM)
LABELS = ("CHANNEL_ADDS_BELIEFS", "CHANNEL_COSTS_BELIEFS", "CHANNEL_INERT",
          "CHANNEL_SPLIT", "INCONCLUSIVE", "VOID")
ENDPOINT = "distinct beliefs ever formed by cycle 3000"


def _artifact() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def _classify(interval: dict, floor: int) -> str:
    """Section 7 of the pre-registration, restated."""
    low, high = interval["low"], interval["high"]
    if low > floor:
        return "COSTS"
    if high < -floor:
        return "ADDS"
    if low >= -floor and high <= floor:
        return "NONE"
    return "UNRESOLVED"


def _label(gates: dict, classes: dict) -> str:
    if not all(gates.values()):
        return "VOID"
    if set(classes.values()) == {"NONE"}:
        return "CHANNEL_INERT"
    routes = {classes["store"], classes["promotion"]}
    if "ADDS" in routes and "COSTS" not in routes:
        return "CHANNEL_ADDS_BELIEFS"
    if "COSTS" in routes and "ADDS" not in routes:
        return "CHANNEL_COSTS_BELIEFS"
    if "COSTS" in routes and "ADDS" in routes:
        return "CHANNEL_SPLIT"
    return "INCONCLUSIVE"


def _label_of(artifact: dict) -> str:
    classes = {name: _classify(row["interval"], artifact["floor"]["floor"])
               for name, row in artifact["contrasts"].items()}
    return _label(artifact["gates"], classes)


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.artifact = _artifact()

    def test_every_gate_passed(self):
        failed = [name for name, ok in self.artifact["gates"].items() if not ok]
        self.assertEqual(failed, [], f"gates failed: {failed}")
        self.assertEqual(len(self.artifact["gates"]), 6)

    def test_the_label_follows_from_the_intervals_and_the_floor(self):
        self.assertEqual(self.artifact["label"], _label_of(self.artifact))
        self.assertIn(self.artifact["label"], LABELS)

    def test_the_label_checker_can_fail(self):
        """A flipped interval must produce a different label."""
        mutated = json.loads(json.dumps(self.artifact))
        row = mutated["contrasts"]["store"]
        row["interval"]["low"], row["interval"]["high"] = (-row["interval"]["high"],
                                                           -row["interval"]["low"])
        self.assertNotEqual(_label_of(mutated), self.artifact["label"])

    def test_every_pair_is_a_belief_difference_from_the_cells(self):
        cells = {(cell["arm"], cell["rotation"], cell["replicate"]): cell
                 for cell in self.artifact["cells"]}
        for name, row in self.artifact["contrasts"].items():
            self.assertEqual([pair["rotation"] for pair in row["pairs"]],
                             self.artifact["rotations"])
            for pair in row["pairs"]:
                base = cells[(row["base"], pair["rotation"], False)]["counts"]["beliefs"]
                treated = cells[(row["treatment"], pair["rotation"], False)]["counts"]["beliefs"]
                self.assertEqual(pair["base"], base)
                self.assertEqual(pair["treatment"], treated)
                self.assertEqual(pair["delta"], treated - base, name)
            self.assertEqual(row["interval"]["n"], len(self.artifact["rotations"]))

    def test_the_endpoint_is_the_belief_count(self):
        self.assertEqual(self.artifact["primary_measure"], ENDPOINT)
        self.assertNotIn("m5", self.artifact["primary_measure"].lower())
        self.assertEqual(set(self.artifact["contrasts"]), {"dose", "store", "promotion"})

    def test_the_reachability_fact_matches_the_cells(self):
        reach = self.artifact["reachability"]
        self.assertEqual(reach["arm"], REFERENCE)
        self.assertFalse(reach["reached"])
        self.assertEqual(sum(reach["experiment_result_rows"]), 0)
        self.assertEqual(sum(reach["experiments_executed"]), 0)
        for cell in self.artifact["cells"]:
            if cell["arm"] == REFERENCE:
                self.assertEqual(cell["stored_rows"].get("experiment_result", 0), 0)
                self.assertEqual(cell["experiments_executed"], 0)
            else:
                self.assertGreater(cell["experiments_executed"], 0)

    def test_the_store_arm_attempted_what_it_dropped(self):
        store = [cell for cell in self.artifact["cells"] if cell["arm"] == STORE_ARM]
        self.assertTrue(store)
        for cell in store:
            self.assertEqual(cell["stored_rows"].get("experiment_result", 0), 0)
            self.assertGreater(cell["result_rows_attempted"], 0)
            self.assertEqual(cell["result_rows_dropped"], cell["result_rows_attempted"])

    def test_the_promotion_arm_dropped_handler_writes(self):
        promotion = [cell for cell in self.artifact["cells"] if cell["arm"] == PROMOTION_ARM]
        self.assertTrue(promotion)
        for cell in promotion:
            self.assertGreater(cell["handler_writes_dropped"], 0)
            self.assertGreater(cell["stored_rows"].get("experiment_result", 0), 0)

    def test_the_arms_are_the_frozen_ones(self):
        self.assertEqual(tuple(self.artifact["arms"]), ARMS)
        for cell in self.artifact["cells"]:
            self.assertEqual(cell["cycles"], self.artifact["cycles"])
            self.assertEqual(cell["engine_seed"], self.artifact["engine_seed"])
            self.assertEqual(cell["stimulus"], self.artifact["world"])

    def test_the_preregistration_is_the_one_that_was_frozen(self):
        digest = hashlib.sha256(PREREG.read_bytes()).hexdigest()
        self.assertEqual(self.artifact["prereg_sha256"], digest)
        text = PREREG.read_text(encoding="utf-8")
        for gate in ("G1 `intervention_live`", "G2 `single_variable`",
                     "G3 `rotation_live`", "G4 `reference_reproduced`",
                     "G5 `floor_measurable`", "G6 `endpoint_is_the_claim`"):
            self.assertIn(gate, text)
        for label in LABELS:
            self.assertIn(label, text)

    def test_early_return_does_not_reach_the_channel(self):
        """The reachability fact is a property of the engine, not of this block."""
        sleep = (REPO / "organica" / "sleep.py").read_text(encoding="utf-8")
        self.assertNotIn("execute_experiments(", sleep)
        environment = (REPO / "organica" / "environment.py").read_text(encoding="utf-8")
        self.assertIn("execute_experiments(", environment)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.page = DOC.read_text(encoding="utf-8")
        self.artifact = _artifact()

    def test_the_page_names_the_label_and_the_gates(self):
        self.assertIn(self.artifact["label"], self.page)
        for gate in self.artifact["gates"]:
            self.assertIn(gate, self.page)

    def test_the_page_states_the_reachability_fact(self):
        self.assertIn("not reached on the shipped path", self.page)
        self.assertIn("SleepService.run()", self.page)


class ArmClassTests(unittest.TestCase):
    """Each treatment overrides the route it declares and nothing else."""

    @staticmethod
    def _overrides(cls) -> set:
        return {name for name in cls.__dict__ if not name.startswith("__")}

    def test_the_store_arm_overrides_only_the_store(self):
        from benchmarks.p3_result_channel import NoResultEventsMemory
        self.assertEqual(self._overrides(NoResultEventsMemory), {"store"})

    def test_the_promotion_arm_overrides_only_the_handler(self):
        from benchmarks.p3_result_channel import NoPromotionService
        self.assertEqual(self._overrides(NoPromotionService),
                         {"execute_experiments", "_store_single_candidate"})


if __name__ == "__main__":
    unittest.main()

"""Checks for the S2 belief-count replication.

The harness in `benchmarks/p3_belief_replication.py` is not run here.  This
module reads the artifact it wrote and asks whether the artifact says what its
own cells say: the label follows from the interval and the floor, the endpoint
is the belief entry of the M5 decomposition, and the page restates the numbers
rather than retyping them.

The test layer is ``static``: it reads committed documents only.
"""
from __future__ import annotations

LAYER = "static"  # benchmarks/test_layers.py: reads committed documents only

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ARTIFACT = REPO / "docs" / "p3_belief_replication.json"
DOC = REPO / "docs" / "P3-BELIEF-REPLICATION.md"
PREREG = REPO / "docs" / "P3-QUESTION-GENERATION-PREREGISTRATION.md"

LABELS = ("BOOKKEEPING", "BELIEFS_RISE", "BELIEFS_FALL", "INCONCLUSIVE", "VOID")
M5_CATEGORIES = ("beliefs", "questions", "dreams", "experiments")


def _artifact() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def _label(interval: dict, floor: float) -> str:
    """The frozen decision rule of Addendum A section A.4.4, restated."""
    low, high = interval["low"], interval["high"]
    if low > floor:
        return "BELIEFS_RISE"
    if high < -floor:
        return "BELIEFS_FALL"
    if low >= -floor and high <= floor:
        return "BOOKKEEPING"
    return "INCONCLUSIVE"


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.artifact = _artifact()

    def test_every_gate_passed(self):
        failed = [name for name, ok in self.artifact["gates"].items() if not ok]
        self.assertEqual(failed, [], f"gates failed: {failed}")

    def test_the_label_follows_from_the_interval_and_the_floor(self):
        floor = self.artifact["floor"]["floor"]
        self.assertEqual(self.artifact["label"], _label(self.artifact["primary"], floor))
        self.assertIn(self.artifact["label"], LABELS)

    def test_the_primary_is_paired_over_the_declared_rotations(self):
        rotations = [row["rotation"] for row in self.artifact["pairs"]]
        self.assertEqual(rotations, self.artifact["rotations"])
        self.assertEqual(self.artifact["primary"]["n"], len(self.artifact["rotations"]))
        for row in self.artifact["pairs"]:
            self.assertEqual(row["delta"], row["no_questions"] - row["full"])

    def test_the_endpoint_is_the_belief_entry_of_the_m5_decomposition(self):
        for cell in self.artifact["cells"]:
            counted = sum(cell["counts"][name] for name in M5_CATEGORIES)
            self.assertEqual(cell["m5_total"], counted, cell["arm"])
        beliefs = [row for row in self.artifact["decomposition"]
                   if row["category"] == "beliefs"]
        self.assertEqual(len(beliefs), 1)
        self.assertTrue(beliefs[0]["counted_by_m5"])

    def test_the_floor_comes_from_the_replicate_cells(self):
        floor = self.artifact["floor"]
        largest = max(1, max(row["difference"] for row in floor["per_arm"].values()))
        self.assertEqual(floor["floor"], largest)
        replicates = [cell for cell in self.artifact["cells"] if cell["replicate"]]
        self.assertEqual(len(replicates), len(self.artifact["arms"]))

    def test_the_checker_can_fail(self):
        # An interval inside the floor implies BOOKKEEPING; the artifact's label
        # is a different one, so a checker comparing the two would fire.
        broken = json.loads(json.dumps(self.artifact))
        broken["primary"] = {"mean": 0.0, "low": -0.5, "high": 0.5, "n": 8}
        implied = _label(broken["primary"], broken["floor"]["floor"])
        self.assertEqual(implied, "BOOKKEEPING")
        self.assertNotEqual(self.artifact["label"], implied)
        # And the rule reaches every non-void label.
        below = _label({"mean": -5.0, "low": -5.5, "high": -4.5, "n": 8},
                       broken["floor"]["floor"])
        self.assertEqual(below, "BELIEFS_FALL")

    def test_no_cell_is_void_for_missing_seconds(self):
        for cell in self.artifact["cells"]:
            self.assertGreater(cell["seconds"], 0, cell["arm"])
            self.assertEqual(cell["cycles"], self.artifact["cycles"])


class PageTests(unittest.TestCase):
    def setUp(self):
        self.artifact = _artifact()
        self.page = DOC.read_text(encoding="utf-8")

    def test_the_page_names_the_label_and_the_primary(self):
        primary = self.artifact["primary"]
        self.assertIn(self.artifact["label"], self.page)
        self.assertIn(str(primary["mean"]), self.page)
        self.assertIn(str(primary["low"]), self.page)
        self.assertIn(str(primary["high"]), self.page)

    def test_the_page_has_no_template_placeholder(self):
        self.assertNotIn("{", self.page)
        self.assertNotIn("}", self.page)

    def test_every_rotation_appears(self):
        for row in self.artifact["pairs"]:
            self.assertIn("| %d |" % row["rotation"], self.page)


class PreregistrationTests(unittest.TestCase):
    def test_the_addendum_supersedes_the_frozen_design(self):
        text = PREREG.read_text(encoding="utf-8")
        self.assertIn("Addendum A — 2026-12-14", text)
        self.assertIn("not run and will not be run", text)
        marker = text.index("Addenda appear below this line")
        self.assertGreater(text.index("Addendum A — 2026-12-14"), marker)

    def test_the_addendum_names_the_replacement_artifacts(self):
        text = PREREG.read_text(encoding="utf-8")
        for path in ("benchmarks/p3_belief_replication.py",
                     "docs/p3_belief_replication.json",
                     "docs/P3-BELIEF-REPLICATION.md"):
            self.assertIn(path, text)


if __name__ == "__main__":
    unittest.main()

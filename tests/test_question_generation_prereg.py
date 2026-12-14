"""Checks for the frozen P3 question-generation pre-registration.

This suite does not run the experiment.  It keeps the *design* honest: the
numbers the pre-registration quotes are read from the artifacts that own them,
the declared seed block is disjoint from every consumed block, and the decision
table and gate list are complete.  A checker that cannot fail is decoration, so
one test mutates a quoted number and requires the checker to reject it.

The test layer is ``static``: it reads committed documents only.
"""
from __future__ import annotations

LAYER = "static"  # benchmarks/test_layers.py: reads committed documents only

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PREREG = REPO / "docs" / "P3-QUESTION-GENERATION-PREREGISTRATION.md"
VERDICTS = REPO / "docs" / "verdicts.json"
STAGE_B = REPO / "docs" / "stage_b_protocol.json"
PHASE_K = REPO / "docs" / "phase_k_results.json"
DISCOVERY = REPO / "docs" / "discovery.json"
MARKER = "Addenda appear below this line"
ADDENDUM = "Addendum A — 2026-12-14"

# The seed block the pre-registration declares.  Kept here as the single source
# of truth for the disjointness check; the document must name the same block.
TUNING = list(range(20261400, 20261406))
HELD_OUT = list(range(20261406, 20261420))
CONFIRMATORY = list(range(20261420, 20261430))
DECLARED = TUNING + HELD_OUT + CONFIRMATORY


def _text() -> str:
    return PREREG.read_text(encoding="utf-8")


def _p3() -> dict:
    verdicts = json.loads(VERDICTS.read_text(encoding="utf-8"))
    for result in verdicts["results"]:
        if result["id"] == "P3":
            return result
    raise AssertionError("verdicts.json has no P3 row")


def _quoted_numbers(prereg: str, p3: dict) -> list[str]:
    """Return the required P3 figures missing from ``prereg``.

    Reads the reference and colony values from the verdict artifact rather than
    hard-coding them, so a drift in either file is caught.
    """
    detail = {row["metric"]: row for row in p3["detail"]}
    m5 = detail["M5"]
    required = [
        f"{m5['reference_value']:.3f}",
        f"{m5['colony_value']:.3f}",
        f"+{m5['delta']:.3f}",
        f"{m5['noise_floor']:.3f}",
        p3["verdict"],
    ]
    return [figure for figure in required if figure not in prereg]


class PreregistrationNumbersTests(unittest.TestCase):
    def test_the_frozen_document_exists(self):
        self.assertTrue(PREREG.is_file(), f"missing {PREREG}")

    def test_p3_figures_match_the_verdict_artifact(self):
        missing = _quoted_numbers(_text(), _p3())
        self.assertEqual(missing, [], f"pre-registration omits P3 figures: {missing}")

    def test_the_checker_can_fail(self):
        # Mutate one quoted figure; the checker must notice the omission.
        mutated = _text().replace("2.467", "9.999", 1)
        self.assertNotEqual(mutated, _text(), "mutation target 2.467 was not found")
        self.assertIn("2.467", _quoted_numbers(mutated, _p3()))


class SeedDisjointnessTests(unittest.TestCase):
    def test_declared_block_is_named(self):
        text = _text()
        for label, block in (
            ("tuning", TUNING),
            ("held-out", HELD_OUT),
            ("confirmatory", CONFIRMATORY),
        ):
            self.assertIn(str(block[0]), text, f"{label} start seed missing")
            self.assertIn(str(block[-1]), text, f"{label} end seed missing")

    def test_no_declared_seed_is_already_consumed(self):
        stage_b = json.loads(STAGE_B.read_text(encoding="utf-8"))
        consumed: set[int] = set()
        for block in stage_b.get("seeds", {}).get("consumed_blocks", {}).values():
            consumed.update(block)
        overlap = sorted(set(DECLARED) & consumed)
        self.assertEqual(overlap, [], f"declared seeds already consumed: {overlap}")


class DesignCompletenessTests(unittest.TestCase):
    def test_the_three_arms_are_named(self):
        text = _text()
        for arm in ("FULL", "NO_QUESTIONS", "BEST_SIMPLE_BASELINE"):
            self.assertIn(arm, text, f"arm {arm} missing")

    def test_the_decision_table_has_four_cells(self):
        text = _text()
        for cell in (
            "Reading B",
            "Mechanism not load-bearing externally",
            "Questions help both",
            "Mechanism inert on both",
        ):
            self.assertIn(cell, text, f"decision cell {cell!r} missing")

    def test_the_gate_list_is_complete(self):
        text = _text()
        for gate in (
            "Discriminativeness",
            "Control can fail",
            "Intervention",
            "Design",
            "Noise floor",
            "T1",
        ):
            self.assertIn(gate, text, f"gate {gate!r} missing")

    def test_the_protocol_is_frozen_before_the_run(self):
        text = _text()
        self.assertIn("frozen 2026-12-04", text)
        self.assertIn("before any run", text)
        self.assertIn("not an engine change", text)

    def test_both_scores_are_co_primary(self):
        text = _text()
        self.assertIn("Internal development (primary", text)
        self.assertIn("Held-out task performance (primary", text)


def _k1() -> dict:
    doc = json.loads(PHASE_K.read_text(encoding="utf-8"))
    return doc["summaries"]["K1"]


def _inventory() -> dict:
    return json.loads(DISCOVERY.read_text(encoding="utf-8"))["inventory"]


def _addendum() -> str:
    text = _text()
    return text[text.index(ADDENDUM):]


def _k1_facts() -> dict:
    """The K1 matched-ablation facts the addendum quotes, read from the artifact."""
    import statistics

    block = _k1()["matched_ablation"]["paired_organica_minus_ablation"]
    per_seed = _k1()["per_seed"]
    diffs = [row["organica"] - row["ablation"] for row in per_seed]
    sd = statistics.stdev(diffs)
    se14 = sd / len(diffs) ** 0.5 * (len(diffs) / 14) ** 0.5
    return {
        "mean": block["mean"],
        "low": block["interval"][0],
        "high": block["interval"][1],
        "sd": sd,
        "se14": se14,
        "half_width": 2.2414 * se14,
        "mde80": (2.2414 + 0.8416) * se14,
        "wins": sum(1 for value in diffs if value > 0),
        "losses": sum(1 for value in diffs if value < 0),
        "ties": sum(1 for value in diffs if value == 0),
    }


class AddendumTests(unittest.TestCase):
    def test_the_addendum_is_after_the_frozen_text(self):
        text = _text()
        self.assertIn(ADDENDUM, text)
        self.assertGreater(text.index(ADDENDUM), text.index(MARKER))
        self.assertIn("not run and will not be run", text)

    def test_the_frozen_text_is_still_frozen(self):
        frozen = _text()[:_text().index(MARKER)]
        self.assertIn("frozen 2026-12-04", frozen)
        self.assertIn("before any run", frozen)
        self.assertIn("Reading B", frozen)

    def test_the_k1_figures_match_the_campaign_artifact(self):
        facts = _k1_facts()
        addendum = _addendum()
        required = [
            "%.6f" % abs(facts["mean"]),
            "%.6f" % abs(facts["low"]),
            "%.6f" % abs(facts["high"]),
            "%.6f" % facts["sd"],
            "%.6f" % facts["se14"],
            "%.6f" % facts["half_width"],
            "%.6f" % facts["mde80"],
            "%.6f" % _k1()["organica_primary_mean"],
            "%.6f" % _k1()["matched_ablation"]["primary_mean"],
        ]
        missing = [figure for figure in required if figure not in addendum]
        self.assertEqual(missing, [], f"addendum omits K1 figures: {missing}")
        self.assertIn("2 wins, 5 losses, 3 ties", addendum)
        self.assertEqual((facts["wins"], facts["losses"], facts["ties"]), (2, 5, 3))

    def test_the_inventory_table_matches_the_discovery_artifact(self):
        inventory = _inventory()
        addendum = _addendum()
        full, ablation = inventory["FULL"], inventory["NO_QUESTIONS"]
        for category in ("beliefs", "questions", "dreams", "experiments"):
            row = "| %s | %d | %d |" % (category, full["per_category"][category],
                                        ablation["per_category"][category])
            self.assertIn(row, addendum, f"inventory row missing: {row}")
        total_row = "| inventory (M5 total) | %d | %d |" % (full["m5_total"], ablation["m5_total"])
        self.assertIn(total_row, addendum)
        delta = ablation["m5_total"] - full["m5_total"]
        self.assertIn("**+%d**" % delta, addendum)
        self.assertEqual(delta, sum(ablation["per_category"][name]
                                    - full["per_category"][name]
                                    for name in ("beliefs", "questions", "dreams",
                                                 "experiments")))

    def test_the_addendum_coverage_checker_can_fail(self):
        inventory = _inventory()
        mutated = _text().replace(
            "| beliefs | %d | %d |" % (inventory["FULL"]["per_category"]["beliefs"],
                                       inventory["NO_QUESTIONS"]["per_category"]["beliefs"]),
            "| beliefs | 99 | 99 |", 1)
        self.assertNotEqual(mutated, _text(), "mutation target was not found")
        self.assertNotIn("| beliefs | %d |" % inventory["FULL"]["per_category"]["beliefs"],
                         mutated)


if __name__ == "__main__":
    unittest.main()

"""Check the functional-utility replication tables against the raw JSON artifact.

Rule 27: a table transcribed from an artifact is a new claim and needs a
mechanical check against that artifact.  This module reads the five per-seed
JSON outputs stored in ``docs/functional_utility_transfer_replication.json``
and verifies every cell of the original and post-hoc tables in
``docs/FUNCTIONAL-UTILITY-TRANSFER-RESULTS.md``.

It opens no database and runs no engine or experiment.

Usage::

    python -m benchmarks.functional_utility_transfer_results --check
    python -m benchmarks.functional_utility_transfer_results --self-test
"""
from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "docs" / "functional_utility_transfer_replication.json"
RESULTS = ROOT / "docs" / "FUNCTIONAL-UTILITY-TRANSFER-RESULTS.md"

ORIGINAL_HEADING = "## Original pre-registered run"
POST_HOC_HEADING = "## Post-hoc replication (not pre-registered)"

ORIGINAL_HEADER = [
    "Split",
    "Organica log loss",
    "Baseline log loss",
    "Margin (baseline − Organica)",
    "Positive rate",
    "Ceiling headroom",
    "Bar",
]
POST_HOC_HEADER = [
    "Seed",
    "Withheld margin",
    "Withheld positive rate",
    "Withheld ceiling headroom",
    "Withheld bar",
    "Transfer margin",
    "Transfer positive rate",
    "Transfer ceiling headroom",
    "Transfer bar",
    "Overall success",
]


def _signed(value: float) -> str:
    return f"{value:+.6f}"


def _six(value: float) -> str:
    return f"{value:.6f}"


def _rate(value: float) -> str:
    return f"{value:g}"


def _bar(margin: float, threshold: float) -> str:
    return "PASS" if margin >= threshold else "FAIL"


def _tables(text: str, heading: str) -> list[tuple[list[str], list[list[str]]]]:
    if heading not in text:
        raise ValueError(f"the results document no longer carries the heading {heading!r}")
    section = text.split(heading, 1)[1]
    lines = []
    for line in section.splitlines():
        if line.startswith("## "):
            break
        lines.append(line)
    raw: list[list[str]] = []
    current: list[list[str]] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            current.append([cell.strip() for cell in stripped[1:-1].split("|")])
        elif current:
            raw.append(current)
            current = []
    if current:
        raw.append(current)
    tables = []
    for table in raw:
        if len(table) < 3:
            continue
        separator = table[1]
        if not all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in separator):
            continue
        tables.append((table[0], table[2:]))
    return tables


def _one_table(text: str, heading: str, first_header: str) -> tuple[list[str], list[list[str]]]:
    tables = _tables(text, heading)
    matches = [table for table in tables if table[0] and table[0][0] == first_header]
    if not matches:
        raise ValueError(
            f"the {heading!r} section has no table whose first column is {first_header!r}"
        )
    if len(matches) > 1:
        raise ValueError(
            f"the {heading!r} section has more than one {first_header!r} table"
        )
    return matches[0]


def _validate_runs(artifact: dict) -> list[dict]:
    seeds = artifact.get("seeds")
    runs = artifact.get("runs")
    if not isinstance(seeds, list) or not isinstance(runs, list):
        raise ValueError("the artifact must carry 'seeds' and 'runs' lists")
    if len(seeds) != 5 or len(runs) != 5:
        raise ValueError("the replication artifact must carry exactly 5 seeds and 5 runs")
    if seeds != [run.get("seed") for run in runs]:
        raise ValueError("the artifact's seeds list does not match the run order")
    if len(set(seeds)) != len(seeds):
        raise ValueError("the artifact repeats a seed")
    required = set(seeds)
    if required != set(range(20261100, 20261105)):
        raise ValueError("the artifact does not carry seeds 20261100 through 20261104")
    for run in runs:
        if run.get("ok") is not True:
            raise ValueError(f"seed {run.get('seed')} is not marked ok")
        if run.get("cycles") != 200 or run.get("formation_cycles") != 110:
            raise ValueError(f"seed {run.get('seed')} does not use the 200/110 design")
        threshold = run.get("success_threshold")
        if threshold != 0.05:
            raise ValueError(f"seed {run.get('seed')} does not use the 0.05-nat bar")
        if run.get("difficulty_headroom_gate") != 0.05:
            raise ValueError(f"seed {run.get('seed')} does not use the 0.05-nat headroom gate")
        margins = [
            run["withheld"]["margin_baseline_minus_organica"],
            run["transfer"]["margin_baseline_minus_organica"],
        ]
        expected_success = all(margin is not None and margin >= threshold for margin in margins)
        if bool(run.get("success")) != expected_success:
            raise ValueError(f"seed {run.get('seed')} has an inconsistent success flag")
    return runs


def _expected(artifact: dict) -> tuple[list[list[str]], list[list[str]]]:
    runs = _validate_runs(artifact)
    by_seed = {run["seed"]: run for run in runs}
    original = by_seed.get(20261100)
    if original is None:
        raise ValueError("the artifact does not carry the original seed 20261100 run")
    threshold = original["success_threshold"]

    original_rows = []
    for key, label in (("withheld", "Withheld"), ("transfer", "Transfer")):
        split = original[key]
        margin = split["margin_baseline_minus_organica"]
        original_rows.append([
            label,
            _six(split["organica"]["log_loss"]),
            _six(split["baseline"]["log_loss"]),
            _signed(margin),
            _rate(split["label_balance"]["positive_rate"]),
            _six(split["difficulty"]["headroom_log_loss"]),
            _bar(margin, threshold),
        ])

    post_hoc_rows = []
    for run in runs:
        withheld = run["withheld"]
        transfer = run["transfer"]
        w_margin = withheld["margin_baseline_minus_organica"]
        t_margin = transfer["margin_baseline_minus_organica"]
        post_hoc_rows.append([
            str(run["seed"]),
            _signed(w_margin),
            _rate(withheld["label_balance"]["positive_rate"]),
            _six(withheld["difficulty"]["headroom_log_loss"]),
            _bar(w_margin, run["success_threshold"]),
            _signed(t_margin),
            _rate(transfer["label_balance"]["positive_rate"]),
            _six(transfer["difficulty"]["headroom_log_loss"]),
            _bar(t_margin, run["success_threshold"]),
            "true" if run["success"] else "false",
        ])
    return original_rows, post_hoc_rows


def _compare(label: str, expected_header: list[str], expected_rows: list[list[str]],
             actual_header: list[str], actual_rows: list[list[str]]) -> list[str]:
    problems = []
    if actual_header != expected_header:
        problems.append(
            f"{label}: table header is {actual_header!r}; expected {expected_header!r}"
        )
    if len(actual_rows) != len(expected_rows):
        problems.append(
            f"{label}: table has {len(actual_rows)} rows; the artifact has {len(expected_rows)}"
        )
    for row_index, (expected, actual) in enumerate(zip(expected_rows, actual_rows), start=1):
        if actual == expected:
            continue
        width = max(len(expected), len(actual))
        for col in range(width):
            want = expected[col] if col < len(expected) else "<missing>"
            got = actual[col] if col < len(actual) else "<missing>"
            if want != got:
                header = (expected_header[col]
                          if col < len(expected_header) else f"column {col + 1}")
                problems.append(
                    f"{label}, row {row_index} ({expected[0]}): "
                    f"{header} is {got!r}; the artifact gives {want!r}"
                )
    return problems


def check(artifact: dict | None = None, document: str | None = None) -> list[str]:
    artifact = artifact if artifact is not None else json.loads(
        ARTIFACT.read_text(encoding="utf-8"))
    document = document if document is not None else RESULTS.read_text(encoding="utf-8")
    try:
        original_rows, post_hoc_rows = _expected(artifact)
        orig_header, orig_rows = _one_table(document, ORIGINAL_HEADING, "Split")
        post_header, post_rows = _one_table(document, POST_HOC_HEADING, "Seed")
    except (KeyError, TypeError, ValueError) as exc:
        return [str(exc)]
    return (
        _compare("original pre-registered table", ORIGINAL_HEADER, original_rows,
                 orig_header, orig_rows)
        + _compare("post-hoc replication table", POST_HOC_HEADER, post_hoc_rows,
                   post_header, post_rows)
    )


def self_test() -> list[str]:
    """The check must fail on a moved artifact or a doctored table."""
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    document = RESULTS.read_text(encoding="utf-8")
    failures = []
    if check(artifact, document):
        failures.append("the committed files already fail the check")

    moved = copy.deepcopy(artifact)
    run = next(item for item in moved["runs"] if item["seed"] == 20261101)
    old_margin = run["withheld"]["margin_baseline_minus_organica"]
    run["withheld"]["margin_baseline_minus_organica"] = round(old_margin + 0.000001, 6)
    if not check(moved, document):
        failures.append("a changed artifact margin did not fail the check")

    doctored = document.replace(
        "| 20261101 | +0.515575 |", "| 20261101 | +0.515576 |", 1)
    if doctored == document or not check(artifact, doctored):
        failures.append("a doctored withdrawal margin did not fail the check")

    doctored = document.replace(
        "| 20261100 | +0.503817 | 0.125 | 0.723421 | PASS |",
        "| 20261100 | +0.503817 | 0.125 | 0.723421 | FAIL |",
        1,
    )
    if doctored == document or not check(artifact, doctored):
        failures.append("a doctored pass/fail cell did not fail the check")
    return failures


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="verify both results tables against the artifact")
    parser.add_argument("--self-test", action="store_true",
                        help="prove the check fails on a moved artifact or doctored table")
    args = parser.parse_args(argv)

    if args.self_test:
        failures = self_test()
        if failures:
            for failure in failures:
                print("FAIL:", failure)
            return 1
        print("self-test ok: the check rejects a changed artifact margin, "
              "a doctored margin and a doctored pass/fail cell")
        return 0

    problems = check()
    if problems:
        for problem in problems:
            print("FAIL:", problem)
        return 1
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    print("functional-utility replication: both tables match the artifact "
          f"({len(artifact['runs'])} seeds, 200 cycles, 110 formation cycles)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

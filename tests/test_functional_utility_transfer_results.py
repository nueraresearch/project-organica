"""The functional-utility replication tables must match the raw JSON artifact."""

from benchmarks import functional_utility_transfer_results as results

LAYER = "static"


def test_the_replication_tables_match_the_artifact():
    assert results.main(["--check"]) == 0


def test_the_replication_checker_can_fail():
    assert results.main(["--self-test"]) == 0

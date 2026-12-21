"""Durable temporal-edge removal in the 0.18.0 engine build.

These tests use temporary databases and no live substrate.
LAYER = "synthetic"
"""

from __future__ import annotations

LAYER = "synthetic"

from organica.memory import MemoryService


def _outgoing(mem: MemoryService, tag: str) -> int:
    row = mem._conn.execute(
        "SELECT COUNT(*) FROM precedes WHERE tag_from = ?", (tag,)
    ).fetchone()
    return int(row[0])


def _tombstones(mem: MemoryService) -> list[tuple[str, str]]:
    return [
        (row[0], row[1])
        for row in mem._conn.execute(
            "SELECT tag_from, tag_to FROM temporal_tombstones "
            "ORDER BY tag_from, tag_to"
        ).fetchall()
    ]


def _seed_edges(mem: MemoryService) -> None:
    mem.store("alpha beta", event_type="observe", source="env")
    mem.store("gamma delta", event_type="observe", source="env")
    mem.store("gamma alpha", event_type="observe", source="env")


def test_tombstone_table_exists_and_is_empty_without_removal(tmp_path):
    mem = MemoryService(str(tmp_path / "mem.db"))
    try:
        row = mem._conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name='temporal_tombstones'"
        ).fetchone()
        assert row is not None
        mem.store("alpha beta", event_type="observe", source="env")
        assert _tombstones(mem) == []
        assert _outgoing(mem, "alpha") >= 1
    finally:
        mem.close()


def test_non_durable_removal_deletes_outgoing_only_and_records_no_tombstone(
        tmp_path):
    mem = MemoryService(str(tmp_path / "mem.db"))
    try:
        mem.store("alpha beta", event_type="observe", source="env")
        mem.store("gamma alpha", event_type="observe", source="env")
        before = _outgoing(mem, "alpha")
        incoming_before = mem._conn.execute(
            "SELECT COUNT(*) FROM precedes WHERE tag_to = 'alpha'"
        ).fetchone()[0]
        assert before >= 1
        assert incoming_before >= 1

        removed = mem.remove_outgoing_temporal_edges("alpha", durable=False)

        assert removed == before
        assert _outgoing(mem, "alpha") == 0
        assert _tombstones(mem) == []
        incoming_after = mem._conn.execute(
            "SELECT COUNT(*) FROM precedes WHERE tag_to = 'alpha'"
        ).fetchone()[0]
        assert incoming_after == incoming_before

        mem.store("beta gamma", event_type="observe", source="env")
        assert _outgoing(mem, "alpha") >= 1
    finally:
        mem.close()


def test_durable_removal_records_pairs_and_blocks_recreation(tmp_path):
    mem = MemoryService(str(tmp_path / "mem.db"))
    try:
        _seed_edges(mem)
        before = _outgoing(mem, "alpha")
        assert before >= 2
        incoming_before = mem._conn.execute(
            "SELECT COUNT(*) FROM precedes WHERE tag_to = 'alpha'"
        ).fetchone()[0]

        removed = mem.remove_outgoing_temporal_edges("alpha", durable=True)

        assert removed == before
        assert _outgoing(mem, "alpha") == 0
        pairs = _tombstones(mem)
        assert ("alpha", "beta") in pairs
        assert len(pairs) == before
        incoming_after = mem._conn.execute(
            "SELECT COUNT(*) FROM precedes WHERE tag_to = 'alpha'"
        ).fetchone()[0]
        assert incoming_after == incoming_before

        # beta tries to recreate alpha -> beta (blocked), and epsilon is a
        # new pair (allowed), so the target gains only the new pair.
        mem.store("beta epsilon", event_type="observe", source="env")
        remaining = mem._conn.execute(
            "SELECT tag_to FROM precedes WHERE tag_from = 'alpha'"
        ).fetchall()
        targets = {row[0] for row in remaining}
        assert "beta" not in targets
        assert "epsilon" in targets
    finally:
        mem.close()


def test_durable_removal_can_be_called_inside_a_batch(tmp_path):
    mem = MemoryService(str(tmp_path / "mem.db"))
    try:
        _seed_edges(mem)
        before = _outgoing(mem, "alpha")
        with mem.batch():
            removed = mem.remove_outgoing_temporal_edges("alpha", durable=True)
        assert removed == before
        assert _outgoing(mem, "alpha") == 0
        assert len(_tombstones(mem)) == before
    finally:
        mem.close()

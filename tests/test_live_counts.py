"""A live count quoted in prose must equal its source, or say when it was true."""
LAYER = "static"  # benchmarks/test_layers.py: the module's execution layer

import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QUESTION_CLAIM = re.compile(r"\b(\d+)\s+questions in `?docs/RESEARCH-QUESTION-REGISTRY\.md`?")
REFRESHED_CLAIM = re.compile(r"\*\*Refreshed 2026-12-15:\*\* .* now holds \*\*(\d+)\*\* questions")


def _live_question_count() -> int:
    registry = json.loads((ROOT / "docs/research_question_registry.json").read_text(encoding="utf-8"))
    return len(registry["questions"])


def _claims(text: str) -> list[int]:
    return [int(m.group(1)) for m in QUESTION_CLAIM.finditer(text)]


def _refreshed_claims(text: str) -> list[int]:
    return [int(m.group(1)) for m in REFRESHED_CLAIM.finditer(text)]


def test_every_document_that_states_the_registry_size_states_the_live_one():
    live = _live_question_count()
    offenders = {}
    for path in sorted((ROOT / "docs").glob("*.md")):
        claims = _claims(path.read_text(encoding="utf-8"))
        stale = [claim for claim in claims if claim != live]
        if stale:
            offenders[path.name] = stale
    assert not offenders, (
        "a document states a registry size that is not the current one (%d): %s" % (live, offenders))


def test_every_refreshed_registry_count_matches_the_live_one():
    live = _live_question_count()
    offenders = {}
    for path in sorted((ROOT / "docs").glob("*.md")):
        claims = _refreshed_claims(path.read_text(encoding="utf-8"))
        stale = [claim for claim in claims if claim != live]
        if stale:
            offenders[path.name] = stale
    assert not offenders, (
        "a document states a refreshed registry size that is not the current one (%d): %s"
        % (live, offenders))


def test_the_refreshed_census_can_fail(tmp_path):
    """A check that cannot fire is decoration: the same claim, one number off, must be caught."""
    stale = _refreshed_claims(
        "**Refreshed 2026-12-15:** `docs/research_question_registry.json` now holds **57** questions (18 closed, 32 open, 2 retired, 6 future).")
    assert stale == [57]
    assert stale != [_live_question_count()]


def test_the_census_can_fail(tmp_path):
    """A check that cannot fire is decoration: the same claim, one number off, must be caught."""
    assert _claims("which of the 23 questions in `docs/RESEARCH-QUESTION-REGISTRY.md` is affordable")
    stale = _claims("which of the 23 questions in `docs/RESEARCH-QUESTION-REGISTRY.md` is affordable")
    assert stale != [_live_question_count()]

# Version-Bump Plan — Layer-1 Ancestry and Window Retention

**Status:** plan. Not an implementation. No engine file changed.
**Applies to:** a future version bump (proposed `0.17.0`), not to `0.16.x`.

## 1. What is documented now (0.16.x)

Two limits are recorded, not fixed, in the current baseline:

1. **Layer 1 vs G0 ancestry.** The audit trace resolves structures to Layer 1.
   Parent chains stop at Layer 1; G0 (raw origin) ancestry is not preserved
   across consolidation. See `docs/BOUNDED-EXPLAINABILITY-AND-PROVENANCE-NOTE.md`.
2. **4,000-event window retention.** The cognition window spans ~1.7 cycles of
   events. A live ancestor stays in the window however old it is; a lineage's
   depth is bounded by ancestor death, not by window recency. See
   `docs/AUDIT-TRACE-SPEC.md` and the ancestry auditor.

Both are measurement limits of the audit layer, not engine bugs. They are
documented so a reader knows the boundary.

## 2. Why they are not fixed in 0.16.x

- The engine is frozen at `v0.9.0` / `audit-trace-v1`. Changing ancestry
  resolution or window retention changes engine behavior, which ends the
  frozen baseline (rule 12).
- Fixing them requires a fresh hash pin (`docs/engine_pin.json`), regenerated
  probes, and a version bump. That is a recorded act, not a silent edit.

## 3. What a fix requires (on the new version bump)

1. **Version bump.** Bump `organica/__init__.py`, `pyproject.toml`,
   `CITATION.cff`, and add a changelog entry. New version, e.g. `0.17.0`.
2. **Fresh hash pin.** Re-run `python -m benchmarks.engine_pin --write` and
   commit the updated `docs/engine_pin.json` (14 modules).
3. **Regenerate probes.** Re-run `benchmarks/audit_trace_probe.py` for all
   three arms (default, stress, forced-tie) and update the ancestry auditor
   results.
4. **Regenerate artifacts.** Update `docs/audit_trace_probe.json`,
   `docs/transfer_provenance.json`, and any document quoting ancestry or
   window figures.
5. **Update the bounded explainability note.** State the new limits, if any,
   and remove the "documented, not fixed" framing once fixed.
6. **Tests.** `tests/test_engine_pin.py` and `tests/test_v1_freeze.py` must
   pass on the new pin.

## 4. What the fix changes (scope)

- **Layer-1 ancestry:** preserve multi-step derivation and parent/source links
  across consolidation and sleep cycles, so an independent reviewer can trace
  any claim back to raw origin without truncated history. Requires changes to
  how structures store parent ids (engine change).
- **Window retention:** measure content age directly (age of the oldest thing
  still held) and ask what actually evicts an item. May require changing the
  window's retention rule (engine change).

## 5. What it does not change

- No change to the audit trace's reconstructibility claim for surviving state.
- No change to the self-sourcing population split or the withdrawn 0.15.0
  figures.
- No change to the functional-utility or causal-sufficiency results.

## 6. Sequencing

Do not start this until the experimental/diagnostic pass stabilises (subject-side
causal-sufficiency run, cross-world transfer run, saved-artifact diagnostic).
Planning a version bump against a moving target wastes the pin.
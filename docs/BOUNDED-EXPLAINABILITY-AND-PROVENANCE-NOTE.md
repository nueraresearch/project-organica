# Bounded Explainability and Provenance Note

**Status:** note. Not a build, not a result, not an outcome.
**Engine:** frozen at `v0.9.0`; nothing here changes it.

## What `audit-trace-v1` proves

- It reconstructs how a surviving structure was derived from the engine's persisted state.
- It resolves reported beliefs to concrete event identifiers (1,056 of 1,056 in the main 0.16.0 regeneration).
- It replays selection contests, including rank-rejected candidates in stress and forced-tie arms.
- It records the three self-sourcing populations separately.

## What it does not prove

- It does not prove causal sufficiency.
- It does not prove independent replication.
- It does not reconstruct the full history of how a structure formed.
- It does not show functional utility or transfer.

## Self-sourcing populations

On `0.16.0`, all three read `0.0 %`:

- distinct supporting transitions behind reported beliefs: 0 of 4,627
- pooled support references across reporting cycles: 0 of 266,659
- all distinct transitions the observer recorded: 0 of 8,364

The engine's lookback excludes sleep rows, so no support transition can be self-sourced on this build.

## Withdrawn pre-fix figures

The earlier non-zero readings came from an observer that read rows the engine does not read. They are withdrawn as measurements, not re-scored:

- 17.9 % (802 of 4,481, 2026-10-26)
- 17.5 %
- 43.2 %

## Stated boundaries

- The cognition window holds 4,000 sleep events, or about 37.2 cycles at 107.47 sleep events per cycle on 0.16.0. Older lineage is unrecoverable once aged out.
- Parent chains terminate at Layer 1, not at raw `G0` experience events.
- Trace metrics are diagnostics of the instrument, not measurements of the organism.
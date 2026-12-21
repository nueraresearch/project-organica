# Causal-Sufficiency Protocol

**Status:** protocol. Not a build result, not an outcome.
**Engine:** frozen at `v0.9.0`; nothing here changes it.

## Question

Replaying saved SQLite state shows procedural fidelity: it shows how the
engine's implemented rule produced the saved structure.  This protocol
tests a different question: whether a saved structure actually drives the
output.

## Arms

1. **Control.** Train Organica on the compositional world. Measure
   held-out prediction.
2. **Intervention.** Remove one structure's outgoing temporal edges from the
   predictor. Measure held-out prediction again.
3. **Sham.** Remove an unrelated structure's outgoing temporal edges.
   Measure held-out prediction again.

## Measurement

- Held-out prediction log loss on withheld events.
- Causal delta = intervention log loss minus control log loss.
- Sham delta = sham log loss minus control log loss.

## Interpretation

- If causal delta exceeds sham delta, the structure is load-bearing.
- If causal delta does not exceed sham delta, the structure is not shown to
  be causally sufficient.
- Replay alone never establishes this.  A trace that reproduces the
  engine's rule is fidelity, not sufficiency.

## Exercisable harness

Run:

```bash
python -m benchmarks.causal_sufficiency_ablation --cycles 40 --json
```

The harness uses a scratch database only.  It does not write to `memory.db`.
It trains the engine, applies the intervention to the predictor, and reports
both deltas.

## Next step

A subject-side intervention removes the structure from the organism's state
and reruns the world.  That is a separate experiment and needs its own
pre-registration.  That pre-registration is now written:
`docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md`.  It fixes the
arms, target and sham selection, seeds, metric, gates, decision rule and
time-course classification.  No cell has run; a dated grant and a built
harness are required before the first cell.
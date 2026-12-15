# Capability sprint — result

**Status:** PASS — the relation-family ranking beats both baselines on held-out worlds; rerun the winning condition on fresh seeds.

Engine `0.16.1` at commit `61237950781c`. Artifact: `docs/capability_sprint.json`.

## The question

Does relation-family separation in the ranking recover the compositional world's law edges at higher precision than the frozen count ranking and tuned baselines, on held-out worlds?

## Primary score

precision at B=40, over the world's law edges, on 12 held-out worlds. Hyperparameters were chosen on 6 disjoint tuning worlds.

The primary budget is 40 and the current engine cap is 112.

## Held-out result

| condition | baseline mean | structural mean | mean gap | 99% interval |
|---|---|---|---|---|
| transition counting | 0.3667 | 0.6750 | +0.3083 | [+0.2771, +0.3479] |
| graph retrieval | 0.5500 | 0.6750 | +0.1250 | [+0.0667, +0.1854] |

The frozen count ranking (the control) scored 0.3667 [0.3167, 0.4083]; it had to sit below 0.50, and it did.

## Confirmatory rerun

The treatment was re-run on 8 fresh worlds: mean precision@40 0.6813 [0.6438, 0.7094].

## The decision

PASS — the relation-family ranking beats both baselines on held-out worlds; rerun the winning condition on fresh seeds.

A pass licenses a **readout** change and a follow-up engine-change decision. It does not license an engine edit: `organica/` is frozen (AGENTS rule 12).

## What this does not establish

- It does not show the engine's **asserted** structure would improve. The finding is at the candidate/readout level.
- It does not establish transfer or generalization beyond these worlds.
- It does not re-score the acquisition campaign's Gate 13.

## Reproduction

```bash
python -m benchmarks.capability_sprint
python benchmarks/capability_sprint.py --holdout 12
```

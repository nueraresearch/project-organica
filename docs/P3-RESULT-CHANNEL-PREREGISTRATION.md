# Does the belief rise pass through the experiment-result channel? — pre-registration

**Status: revision 2, frozen 2026-12-14, before any judged cell of this block ran.** The gates,
the contrasts and the decision rule below are fixed. A change needs a dated addendum; the rule is
not edited to match a result.

Revision 1 of this document was written earlier the same day and assumed the channel was live in
the S2 configuration. A 60-cycle smoke run before any judged cell found that it is not (§1b). The
revised design is frozen before the first 3,000-cycle cell; no cell of revision 1 ran, and no
number in this document comes from a cell of this block.

This document is the mechanism test that `docs/P3-QUESTION-GENERATION-PREREGISTRATION.md`
Addendum A §A.4.5 licenses after `BELIEFS_RISE`. It adds a new block; it does not reopen P3 and
it does not amend Addendum A.

## 1. What was measured, and what it leaves open

S2 (`docs/P3-BELIEF-REPLICATION.md`, artifact `docs/p3_belief_replication.json`) ran the shipped
engine `0.16.1` on `lattice_L1`, design `L1_hub1_t3_disjoint`, 3,000 cycles, engine seed
`20261023`, on 8 phase offsets of one stream. It found that removing question generation raises
the number of distinct beliefs ever formed: `FULL` **23.625** against `NO_QUESTIONS` **25.000**,
paired difference **+1.375**, 95% interval **[1.125, 1.75]**, higher on **8 of 8** rotations,
floor **1** item. Label `BELIEFS_RISE`.

The same cells show the treatment moving more than the beliefs: questions **10.75 → 0**,
dreams **22.5 → 19.875**, experiments **18.375 → 14.5**, investigations **18.375 → 14.5**,
theories **14.75 → 15.75**. A count of distinct structures cannot say where the extra beliefs come
from. That is the question here.

## 1b. The reachability fact — found before any judged cell

Addendum A §A.1.1 describes the channel as "every experiment stores an `experiment_result` event
back into memory (`organica/sleep_inquiry.py:327`)". The write is real. **It is never reached on
the path that produced the P3 and S2 numbers.**

- `SleepService.run()` selects experiments (`sleep.py:347`) and stores the candidates, and
  **never calls `execute_experiments()`.**
- The only caller in the package is `organica/environment.py:216`, in
  `ActiveInquiry.step_and_sleep()`, which orchestrates perceive → sleep → intervene. The daemon
  `run_continuous.py:169` calls `run_sleep_cycle()` alone, as do the force-matrix campaign,
  Phase K and S2.

A 60-cycle smoke cell of the S2 configuration wrote **zero** `experiment_result` rows, made
**zero** store attempts and executed **zero** experiments. So in the configuration that produced
`BELIEFS_RISE` the result channel is not entered at all: no result row can have contributed to
the +1.375, and an arm that "closes" the channel would be a check that cannot fire (rule 25c).

Two consequences fix the design:

1. **The reachability fact is reported as a fact**, measured in this block, not inferred.
2. **A mechanism test needs a live channel.** The live arms call the engine's own
   `execute_experiments()` once per cycle with the experiments the cycle proposed — the same call
   `ActiveInquiry.step_and_sleep()` makes at `environment.py:216`. This is assembly of an existing
   engine path, not new engine behaviour, and no engine file is edited (rule 17c).

A structural consequence, stated before the cells: in a no-questions arm every experiment is a
dream verification whose expected outcomes are the literal strings `validated` and `refuted`
(`sleep_inquiry.py:262`). Those strings never appear in the world's event text, so the default
executor cannot validate one, and the dream→hypothesis promotion branch (`sleep_inquiry.py:377`)
cannot fire in this block. What the live arms can move is the event route into the graph and the
handler's refutation writes.

## 2. What the channel is

`organica/sleep_inquiry.py` `execute_experiments()` does two different things with every executed
experiment:

- **The event row.** One row per experiment with `event_type="experiment_result"`
  (`sleep_inquiry.py:327`). `MemoryService.store()` builds co-occurrence and temporal edges and
  updates the tag-frequency counter for every event type except `"sleep"` (`memory.py:277`), so
  these rows enter the structure the belief layer reads.
- **The handler writes.** It updates the matching prior hypothesis (`support_count`,
  `confidence`, `contradiction_count`), closes a validated question, and promotes a validated
  dream into a new hypothesis (`sleep_inquiry.py:360`, `:373`, `:399`). All three write through
  `_store_single_candidate()`, which stores a `"sleep"` row and therefore does **not** touch the
  graph (`sleep_selection.py:445`).

So the channel is one mechanism with two routes: the **event** route into the graph, and the
**handler** route into stored candidate state. This block separates them.

## 3. The question

When the result channel is live, does closing either route change the number of distinct beliefs
ever formed? And — measured, not assumed — is the channel reached at all in the configuration
that produced `BELIEFS_RISE`?

## 4. Arms, world and unit — frozen

| item | value |
|---|---|
| arms | `NO_QUESTIONS`, `NO_QUESTIONS_EXECUTES`, `NO_QUESTIONS_EXECUTES_NO_EVENTS`, `NO_QUESTIONS_EXECUTES_NO_PROMOTION` |
| reference | `NO_QUESTIONS` in this block, cross-checked against S2's own cells |
| world | `lattice_L1`, design `L1_hub1_t3_disjoint` (`organica/branch_streams.py`) |
| rotations | 0–7, phase offsets of the same stream |
| cycles | 3,000 per cell, 8 events per cycle (`organica.streams.EVENTS_PER_CYCLE`) |
| engine seed | `20261023`, `PYTHONHASHSEED=0` |
| unit | one arm × one rotation × one 3,000-cycle run |
| cells | 4 arms × 8 rotations, plus a second-process replicate of rotation 0 in each arm |

**`NO_QUESTIONS`** is the Phase K / force-matrix subclass: `_form_theories_and_questions()`
returns no questions and keeps the theories (`benchmarks/force_matrix.py`). This arm is the S2
configuration: no experiments are executed.

**`NO_QUESTIONS_EXECUTES`** is the same service, and after each cycle the harness calls
`execute_experiments(experiments=report.experiments)` — the engine's own execution path. The
channel is live.

**`NO_QUESTIONS_EXECUTES_NO_EVENTS`** is the same, on a `MemoryService` subclass that drops
`store()` calls with `event_type == "experiment_result"` and counts them. Every other event type
passes through unchanged. The experiment still executes, the handler still runs; only the row
into the graph is missing.

**`NO_QUESTIONS_EXECUTES_NO_PROMOTION`** is a service subclass that sets a flag around
`execute_experiments()` and drops the `_store_single_candidate()` calls made inside that call.
The `experiment_result` row is still written; only the handler's candidate writes are missing.

Both treatments change the **subject**, not an observer of it (rule 22). Neither is a shipped
build (rule 31): a result is a direction on this engine, not a claim about Organica.

## 5. Endpoint

**Primary:** distinct beliefs ever formed by cycle 3,000 — the count of distinct
`report.hypotheses` ids seen on any cycle. It is the S2 endpoint, unchanged. The M5 sum is **not**
scored and not summed anywhere in the decision (rule 23a).

**Secondary, recorded and not decisive:** questions, theories, dreams, investigations,
experiments; experiments executed per cell; `experiment_result` rows stored and attempted;
handler writes dropped; stored rows by event type; seconds per cell.

## 6. Gates — frozen, all six must pass

| gate | what it checks |
|---|---|
| **G1 `intervention_live`** | Read back from the events table, not assumed: the `NO_QUESTIONS` cell stores **zero** `experiment_result` rows and executes **zero** experiments (the reachability fact); every live arm executes **at least one** experiment per cell and stores **at least one** result row, except the store-closed arm, whose attempts are all dropped and whose stored rows are **zero**; every promotion-closed cell drops **at least one** handler write and still stores result rows. |
| **G2 `single_variable`** | Every cell stores exactly the same number of `event` rows (bootstrap plus 3,000 × 8 cycle events) on the same stimulus, every arm produces zero questions, and the arms differ from `NO_QUESTIONS_EXECUTES` only by the declared override. |
| **G3 `rotation_live`** | The belief count varies across the 8 rotations in at least one arm, and every cell ends with at least one live belief and one live theory (the reference is not dead). |
| **G4 `reference_reproduced`** | This block's `NO_QUESTIONS` belief counts equal S2's own `NO_QUESTIONS` cells on all 8 rotations, exactly. A mismatch means the block is not the S2 configuration and the reachability fact is about a different run. |
| **G5 `floor_measurable`** | A second-process replicate of rotation 0 exists in every arm; the floor is the larger of one item and the largest absolute replicate difference. |
| **G6 `endpoint_is_the_claim`** | The scored quantity is the distinct-belief count from `report.hypotheses`; the artifact's pairs are belief differences; the M5 sum appears nowhere in the decision. |

A gate that fails makes the block **`VOID`**. `VOID` is not evidence in either direction
(rule 31b): the block measured nothing it can use, and the remedy is a new preregistration.

## 7. Contrasts and the decision rule — frozen

Each contrast is paired over the 8 rotations. The interval is a percentile bootstrap of the mean
over rotations: 95%, 10,000 replicates, seed `20261214`.

| contrast | computation | reads as |
|---|---|---|
| **L — dose** | `NO_QUESTIONS_EXECUTES` − `NO_QUESTIONS` | positive when making the channel live **raises** the belief count |
| **S — the event route** | `NO_QUESTIONS_EXECUTES_NO_EVENTS` − `NO_QUESTIONS_EXECUTES` | positive when not writing the result rows raises the count, so the written rows lower it |
| **P — the handler route** | `NO_QUESTIONS_EXECUTES_NO_PROMOTION` − `NO_QUESTIONS_EXECUTES` | positive when the handler's candidate writes lower the count |

With `f` the floor from G5, the interval `[lo, hi]` of a contrast is classified:

| condition | class |
|---|---|
| `lo > f` | `COSTS` — the route lowers the belief count |
| `hi < −f` | `ADDS` — the route raises the belief count |
| `lo ≥ −f` and `hi ≤ f` | `NONE` — the route does not move the count beyond the floor |
| anything else | `UNRESOLVED` |

The block's label follows from the three classes:

| classes | label |
|---|---|
| any gate fails | `VOID` |
| `L`, `S` and `P` all `NONE` | `CHANNEL_INERT` |
| at least one of `S`, `P` is `COSTS`, none is `ADDS` | `CHANNEL_COSTS_BELIEFS` |
| at least one of `S`, `P` is `ADDS`, none is `COSTS` | `CHANNEL_ADDS_BELIEFS` |
| one of `S`, `P` is `COSTS` and the other is `ADDS` | `CHANNEL_SPLIT` |
| anything else | `INCONCLUSIVE` |

The label names **which routes moved** and which way, from the same artifact. No other label is
available, and no label is computed after the cells are seen.

## 8. What each label licenses — written before the cells

- **`CHANNEL_ADDS_BELIEFS`.** The result feedback adds beliefs when it is live. The next step is a
  versioned engine hypothesis about result-driven belief promotion, tested on the shipped build
  with its own same-build control and seed axis (rule 31) — not a measure change. It does **not**
  explain the S2 rise unless the shipped configuration also reaches the channel, and G1 says it
  does not.
- **`CHANNEL_COSTS_BELIEFS`.** The result feedback removes beliefs when it is live, so results are
  a drag. The next test is the **sign** of the result, not its presence.
- **`CHANNEL_INERT`.** Making the channel live changes nothing and closing either route changes
  nothing. The next build is on the dream and investigation supply, and no result-channel change
  follows.
- **`CHANNEL_SPLIT`.** The two routes disagree in sign, so the channel is not one mechanism. The
  next arm closes both together; no engine claim is licensed by this block.
- **`INCONCLUSIVE`.** No decision. The remedy is more rotations or a second stimulus, in a new
  preregistration, not a re-reading of this block.
- **`VOID`.** Nothing. No inference is drawn from any arm.
- **The reachability fact licenses one thing on its own**, whichever label the live block gets:
  the shipped path never executes an experiment, so no result row can be part of any measurement
  the daemon or the campaigns have produced. A later decision to close the loop in the daemon is
  an engine decision with its own record, and this block does not make it.

## 9. Comparators fixed in advance

The reference numbers in this document come from `docs/p3_belief_replication.json` (S2, committed
at `4f73f60`) and were read before this block ran. The floor is a one-item resolution floor plus a
measured replicate difference. No threshold in this document is recomputed on the block it judges
(rule 19); G4 is the only check that looks at S2's cells, and it is a reproduction check, not a
bar that a treatment must beat.

Cost, stated before the run: 36 cells at roughly 250–300 s each on 3 workers, about 55 minutes.

## 10. Limits, stated before the cells

- One stimulus, one family, one engine build. The eight rotations are phase offsets of one
  stream, so the block measures phase sensitivity on `lattice_L1`, not a world family.
- The treatments are in-process subclasses, and the live arms call one engine method once per
  cycle. They share one build and one stimulus, which is what makes the contrast a comparison,
  and it is not the shipped organism (rule 31a).
- Because no expected outcome can match, every live result is `refuted` in this block. The
  validated path, including dream→hypothesis promotion, is **not** measured here, and no label
  speaks to it.
- A belief count says how many beliefs were formed, not whether they are right. No held-out
  score, no capability claim and no measure change follows from any label.
- The two routes are closed one at a time. A route that `NONE` on its own may still interact with
  the other; this block cannot see that, and says so rather than inferring it.

## 11. Artifacts and checks

- Harness: `benchmarks/p3_result_channel.py` (`--measure`, `--finish`, `--render`, `--check`).
- Artifact: `docs/p3_result_channel.json`; per-cell parts under `docs/p3_result_channel/parts/`.
- Page: `docs/P3-RESULT-CHANNEL.md`, rendered from the artifact.
- Tests: `tests/test_p3_result_channel.py`.
- The artifact records the SHA-256 of this document. `--check` fails if the document changed
  after the block ran, so a post-hoc edit cannot pass as the frozen protocol.

# When to evict: the eviction-schedule studies

Declared on November 16, 2026, before any execution of a schedule arm and
before any outcome of one exists. One contributor authorized it and the team
has not reviewed it. Everything here is exploratory train/dev work outside
the main experiment matrix, as
[exploratory-controls.md](../../exploratory-controls.md) defines. No
test-split run is authorized.

## Why

Three results of the RTX A6000 cohort point at when the first turn is
evicted, not at how much is kept. Counts are oracle task-seed cells.

- At 50% retention with the engine's default schedule, AgentKV solves 28 of
  171 with no rebuild, 48 and 52 with the fixed and dynamic rebuild, against
  62 for full cache ([57-task analysis](a6000-dev57-controls.md)).
- On the 19 first tasks, a rebuild at the first trigger check, which compacts
  the first turn once after all of it has been read, solves 21 of 57 against
  10 without it and 20 for full cache
  ([record](a6000-dev19-prefill.md)). Those tasks produced the hypothesis.
- An arm that evicts nothing while the system turn is read, and holds about
  337 more entries per layer and head for it, solves 54 of 171 with no
  rebuild. Pinning the prompt at that entry count solves 35
  ([record](a6000-dev57-prompt-budget.md)).

Two things are untested. The first-turn result has not been run on tasks that
did not produce it, at an unchanged 50% target and with the attempt's rebuild
still available. And nothing has been run on later turns, which the default
schedule also selects chunk by chunk. In the saved prompt-budget arms, 47%
to 48% of the tool observations read after the first turn are longer than
450 characters, roughly one 128-token chunk, and they hold 94% to 96% of the
later observation text.

Two papers are close, read at abstract level only. One delays the compaction
of an agent's turns and recovers much of the loss on search tasks, and never
compresses the system prompt, tools or query (arXiv 2608.00902). The other
shows that evicting chunk by chunk scores each chunk without the question in
view (arXiv 2506.17121). Neither covers the first turn of an agent that
changes state through tools, or compares deferring eviction with rebuilding.

## What changes

`eviction_schedule`, defined in
[exploratory-controls.md](../../exploratory-controls.md#eviction-schedule),
changes when the selector runs during prefill. `first_turn` compacts the
first transcript once after all of it is read. `turn` does that for every
appended block. The selector, the retention target and eviction during
decoding are unchanged, so every token is generated from a cache that holds
exactly its target, $\lceil n / 2 \rceil$ entries for a transcript of $n$
tokens.

While a deferred block is read, the cache holds it whole on top of what it
already kept. That transient excess is the cost of the schedule and is
reported. For the first turn it is the transcript itself, about 3,355
entries per layer and head, which a 50% arm also reaches once its transcript
passes about 6,710 tokens.

## Declared studies

Both keep Qwen3.5-9B, the v4 prompt, sampling, seeds 17, 29 and 31, the
120-second shared budget, two attempts, the 24 GiB cap, the recovery
thresholds, the markers and the retention measurement of the controls
studies. Retention is 50% throughout.

| Study | Tasks | Conditions | Cells |
| --- | --- | --- | ---: |
| [Schedule, first tasks](../../../configs/qwen9b/a6000/dev19-schedule-v1.json) | The 19 tasks of the [reference arms](a6000-cohort-design.md) | AgentKV with the first turn deferred, with no rebuild and with the fixed rebuild; AgentKV with every turn deferred and no rebuild; R-KV with every turn deferred and no rebuild | 228 |
| [Schedule, new tasks](../../../configs/qwen9b/a6000/dev38-schedule-v1.json) | The 38 tasks of the cohort's confirmation | The three AgentKV conditions | 342 |

Reference outcomes are the cohort's never, fixed, dynamic and full-cache arms
and its rebuild-before-the-first-action arms from source `6164ba9`, and the
unpinned arm of equal entry count from source `c49fb91`.

The first-turn arm is rerun on the 19 first tasks instead of being taken from
the earlier study, so that all 57 tasks come from one source, carry the
retention measurement and can be followed by the fixed rebuild. StreamingLLM
is not run. It keeps the same positions under any schedule and solved nothing
with or without a single compaction of the first turn.

## Hypotheses and analysis

All differences are in oracle success within the 120-second budget, paired by
task and seed within the A6000 cohort. "Streamed" is the default schedule.

| | Comparison (AgentKV 50%) | Tasks | Expectation |
| --- | --- | --- | --- |
| E1 | First turn deferred, no rebuild, minus streamed with no rebuild | The 38 new | Positive |
| E2 | Every turn deferred minus first turn deferred, neither rebuilt | 57 | Positive |
| E3 | First turn deferred with the fixed rebuild minus without it | 57 | None declared |
| E4 | Every turn deferred, no rebuild, minus full cache | 57 | None declared |
| E5 | Every turn deferred, no rebuild, minus streamed with the dynamic rebuild | 57 | None declared |
| E6 | First turn deferred with the fixed rebuild minus streamed with the fixed rebuild | 57 | None declared |

E1 is declared on the 38 new tasks only. The 19 first tasks produced it, and
a rerun there at the same seeds would largely reproduce trajectories whose
outcomes are known. The other five involve at least one arm with no outcome
anywhere.

E1 and E3 decide the reading. If E1 is supported, the first-turn result holds
on tasks that did not produce it. If E3 is then supported, a rebuild restores
something a well-timed first selection does not. If E3 is unresolved, these
studies give no evidence that a rebuild adds success once the first turn is
read whole, which is not evidence that it adds none. E2 says whether later
turns need the same treatment. E4 and E5 place a schedule with no rebuild
against full cache and against the cohort's best rebuild arm. E3 and E6 with
the earlier fixed-minus-never difference form a two-by-two of schedule and
rebuild.

Each comparison is reported with the shared analysis's paired task bootstrap
and with a 95% interval that resamples whole task families, 10,000 draws
each, unadjusted and with a Holm adjustment across E1 to E6. A comparison
counts as supported only when both intervals exclude zero, and for E1 and E2
only in the expected direction. An interval that includes zero is unresolved,
not equivalence. The analysis is
[`scripts/report_schedule_study.py`](../../../scripts/report_schedule_study.py)
over `comet.declared`, committed with this record and run end to end on the
existing exports with stand-in arms.

Reported descriptively, without a criterion:

- The six comparisons on first-attempt success, and on the 19, the 38 and
  the 57 tasks separately.
- The rebuild's gain with the first turn deferred minus its gain when
  streamed, with the same intervals.
- First turn deferred against full cache, the fixed and dynamic rebuilds and
  the unpinned arm of equal entry count; every turn deferred against the
  streamed never and fixed arms.
- On the 19 first tasks: the rerun first-turn arm against the earlier
  rebuild-before-the-first-action arm, and R-KV with every turn deferred
  against R-KV streamed and R-KV with that earlier rebuild.
- `system_prompt_retained` and `task_statement_retained` at the first action.
- Peak KV bytes, the largest deferred block and the number of compactions
  per attempt, from the saved trajectories.
- Attempts per cell, attempt seconds, generated tokens, decode throughput,
  compaction seconds, rebuilds and rebuild seconds, how attempts open,
  rejected logins, every runtime failure and per-cell charged I/O.

Expected size, recorded so it cannot be adjusted afterward. On the 38 new
tasks the streamed never arm solves 18 of 114. The difference on the 19
first tasks was 19 points; if it holds, the deferred arm solves about 40.
Family intervals in the 57-task analyses were 6 to 16 points either side and
will be wider on 38 tasks, so an E1 under about 10 points is likely to stay
unresolved. There is no pilot for E2. A difference under about 8 points is
likely to stay unresolved, so an unresolved E2 is the most probable outcome
and would not show that later turns are unaffected.

## Execution

The option is new code, so the studies run from a new source pin with its own
managed runtime, qualified with the same live checks as the cohort. The
in-process checks include the schedule against the installed selectors: one
selection over a deferred first turn must keep exactly the entries a rebuild
of the same turn keeps, and every-turn deferral must hold the target at every
decoded token. Those checks need the pinned selectors and had not run
anywhere when this was recorded. The checks that need no selector passed.

A 10-cell [smoke run](../../../configs/qwen9b/a6000/schedule-smoke-v1.json)
on two tasks precedes the studies and is kept outside them. It runs the
unchanged AgentKV never arm and the four new arms, and must show that:

- in both first-turn arms, the first retention event of every attempt
  carries `deferred_tokens` equal to its `logical_cached_tokens` and its
  `physical_before`, and no later event of the attempt carries it;
- in both every-turn arms, every retention event either carries
  `deferred_tokens` or evicts exactly one entry;
- in the four new arms, every completed attempt ends holding exactly its
  target, $\lceil n / 2 \rceil$;
- the unchanged arm records no `deferred_tokens` and no `eviction_schedule`.

[`scripts/check_schedule_smoke.py`](../../../scripts/check_schedule_smoke.py)
checks these four conditions on the saved run and was committed with this
record.

It also compares two first-attempt token streams, neither as a gate: the
unchanged arm with the reference study, and the first-turn arm with the
rebuild-before-the-first-action arm at the same task and seed. Earlier smoke
runs matched until a tool observation printed the same values in another
order. Smoke outcomes are not results.

The two studies run one after the other with the workers, node-local storage
and guard limits of the [cohort design](a6000-cohort-design.md). A study the
guard stops is void as a whole.

## Known in advance

- A scheduled arm exceeds its retention target while it reads a block. No
  peak-memory saving is claimed for it from its retention.
- The new arms run from a later source and at a later time than the
  reference arms. Outcomes depend on wall-clock speed, so decode throughput
  is reported by arm.
- The reference arms carry no retention measurement.
- The 38 tasks are variants of the 19 task families.
- The every-turn schedule defers prefill only. Decoding still evicts token
  by token.
- Scoring entries with the task in view while still evicting chunk by chunk
  is a different remedy and is not run.
- One model, one benchmark, 50% retention, 128-token chunks, one device.

## Status

Declared on November 16, 2026. Setup, qualification and the smoke run passed
on November 26, 2026 from source `9033d07`. The in-process checks that need
the pinned selectors ran for the first time in that qualification and
passed, and the smoke run met its four conditions.

The two studies ran on November 26, 2026 without a guard trip, and the
declared analysis over the 57 tasks is [reported](a6000-dev57-schedule.md).
E1 is supported after the Holm adjustment: on the 38 new tasks the deferred
first turn with no rebuild solves 46 of 114 cells against 18 for the default
schedule. E2 to E6 are unresolved.

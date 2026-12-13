# Qwen3.5-9B on the RTX A6000: AgentKV's published schedule, on 57 tasks

The reference-schedule study finished, so the declared analysis G1 to G6 can
be reported. One of the six comparisons is supported after the Holm
adjustment and five are unresolved. Intervals in this summary are family
intervals.

- With the published trigger and a 4,096-entry budget (arm A), AgentKV
  solves 63 of 171 task-seed cells against 28 for the cohort's streamed arm
  at 50%, +20.5 points [8.2, 33.3]. G2 is supported. Against the 62 cells of
  the full cache the difference is +0.6 points [-1.2, 2.3], and G1 is
  unresolved.
- Arm A solves what the full cache solves while holding what the full cache
  holds. The trigger made a selection in 176 of its 340 attempts and none in
  the other 164. Its attempts attended to 96.8% of the full cache on a token
  average, and 339 of the 340 held more than the budget's 128 MiB at their
  peak. It saves no memory worth claiming, as the design said in advance.
- The same budget held at every turn (arm B) solves 65 cells. That is +1.8
  points against the full cache [-5.8, 8.8], -3.5 against every turn
  deferred at 50% [-8.8, 1.2] and +1.2 against arm A [-6.4, 8.8]. G4, G5 and
  G6 are unresolved, which is not evidence of equality.
- Arm B is the arm that bounds the cache. 310 of its 336 attempts end at
  exactly 4,096 entries, under a median transcript of 8,998 tokens, and the
  other 26 were cut off by the time budget while reading. Its mean peak KV
  on the 38 new tasks is 197 MiB against 325 MiB for the full cache. Every
  one of its attempts still peaks above 128 MiB, because a block is read
  whole before the turn's selection.
- The streamed arm's loss is therefore not a loss of AgentKV as published.
  It belongs to this backend's per-chunk schedule, which the
  [schedule studies](a6000-dev57-schedule.md#limits) already stated as a
  limit.

[Compact evidence](a6000-dev57-published-schedule.json) |
[Declared design](a6000-published-schedule-design.md) |
[Eviction schedule on 57 tasks](a6000-dev57-schedule.md)

## Outcomes

The [first](../../../configs/qwen9b/a6000/dev19-published-v1.json) and
[second](../../../configs/qwen9b/a6000/dev38-published-v1.json)
configurations ran unchanged: two AgentKV conditions on the 19 and the 38
dev tasks, seeds 17, 29 and 31, 342 cells and 676 attempts. Neither arm
rebuilds. Reference rows come from the cohort's reference arms and the
schedule studies. Counts are cells, out of 171 for all 57 tasks and out of
114 for the 38 new ones.

| Condition | Oracle of 171 | First attempt of 171 | Oracle of 114 | First attempt of 114 | Attempts | Passing attempts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 62 | 51 | 42 | 35 | 339 | 98 |
| Streamed at 50%, never (reference) | 28 | 19 | 18 | 12 | 320 | 33 |
| First turn deferred at 50%, never (reference) | 67 | 51 | 46 | 36 | 337 | 103 |
| Every turn deferred at 50%, never (reference) | 71 | 57 | 45 | 37 | 336 | 109 |
| A. Published trigger, 4,096 entries | 63 | 52 | 44 | 35 | 340 | 98 |
| B. 4,096 entries held every turn | 65 | 55 | 41 | 38 | 336 | 98 |

On the 19 first tasks, out of 57 cells, the six rows solve 20, 10, 21, 26,
19 and 24 in oracle success and 16, 7, 15, 20, 17 and 17 on the first
attempt.

Arms A and B are named by their budget and by the entries they held, never
by a retention percentage. An entry budget is not a fraction of the
transcript, which departs from the contract's retention definition
([design](a6000-published-schedule-design.md#what-changed)).

## The six declared comparisons

Differences are in oracle success, in percentage points, paired by task and
seed over all 57 tasks, with the paired task bootstrap and the family
interval (10,000 draws). The Holm p-values adjust across the six. A
comparison is supported when both intervals exclude zero, and G2 only in the
expected positive direction. A p-value of 0.0006 is the floor of 10,000
draws times six. The analysis script was committed with the design before
either arm had run and ran unchanged; its hash is in the compact evidence.

| | Comparison | Difference | Task interval | Family interval | Holm p | Outcome |
| --- | --- | ---: | --- | --- | ---: | --- |
| G1 | Arm A minus full cache | +0.6 | [-2.9, 4.1] | [-1.2, 2.3] | 1.0 | Unresolved |
| G2 | Arm A minus streamed never | +20.5 | [11.7, 29.8] | [8.2, 33.3] | 0.0006 | Supported |
| G3 | Arm A minus every turn deferred never | -4.7 | [-12.9, 2.9] | [-14.0, 4.7] | 1.0 | Unresolved |
| G4 | Arm B minus every turn deferred never | -3.5 | [-9.4, 1.8] | [-8.8, 1.2] | 0.904 | Unresolved |
| G5 | Arm B minus full cache | +1.8 | [-4.7, 7.6] | [-5.8, 8.8] | 1.0 | Unresolved |
| G6 | Arm B minus arm A | +1.2 | [-5.8, 7.6] | [-6.4, 8.8] | 1.0 | Unresolved |

The design recorded its expected sizes before the run. Arm A was expected to
solve about what the full cache solves, 62 of 171, with G1 near zero and G2
near +20 points, and G1 and G3 were expected to stay unresolved. Arm A
solved 63, G1 is +0.6 and G2 is +20.5. There was no pilot and no expected
sign for arm B.

The design said G1 and G2 are read together with the entries arm A held: an
arm that solves what the full cache solves while holding what the full cache
holds has saved nothing. That is what happened, and
[Entries held](#entries-held) gives the measurements. G4 compares a fixed
budget with a proportional one under the same schedule and is unresolved. G5
and G6 say what holding the published budget at every token costs, and
neither resolves a cost. Their family intervals reach 6 to 9 points either
side, so a cost of that size is not excluded.

Reported descriptively, as declared, with task and family intervals:

| | First attempt, 57 tasks | Oracle, 19 first tasks | Oracle, 38 new tasks |
| --- | --- | --- | --- |
| G1 | +0.6 [-2.3, 3.5] [-2.3, 3.5] | -1.8 [-7.0, 3.5] [-7.0, 3.5] | +1.8 [-2.6, 6.1] [-2.6, 6.1] |
| G2 | +19.3 [11.7, 27.5] [7.0, 32.2] | +15.8 [0.0, 29.8] [1.8, 29.8] | +22.8 [12.3, 34.2] [10.5, 36.0] |
| G3 | -2.9 [-10.5, 4.7] [-9.4, 4.7] | -12.3 [-31.6, 5.3] [-31.6, 5.3] | -0.9 [-7.9, 6.1] [-8.8, 7.0] |
| G4 | -1.2 [-7.0, 5.3] [-8.2, 7.0] | -3.5 [-14.0, 5.3] [-14.0, 5.3] | -3.5 [-10.5, 3.5] [-9.6, 2.6] |
| G5 | +2.3 [-4.1, 9.4] [-4.7, 9.4] | +7.0 [-5.3, 17.5] [-5.3, 17.5] | -0.9 [-7.9, 6.1] [-7.0, 6.1] |
| G6 | +1.8 [-5.3, 8.8] [-4.7, 9.4] | +8.8 [-5.3, 22.8] [-5.3, 22.8] | -2.6 [-9.6, 4.4] [-10.5, 4.4] |

The other comparisons the analysis script listed before any outcome, in
oracle success over the 57 tasks with task and family intervals:

| Comparison | Cells | Difference | Task interval | Family interval |
| --- | --- | ---: | --- | --- |
| Arm A minus first turn deferred never | 63 against 67 | -2.3 | [-9.9, 4.7] | [-14.6, 7.0] |
| Arm B minus streamed never | 65 against 28 | +21.6 | [14.0, 29.8] | [10.5, 33.9] |
| Arm B minus first turn deferred never | 65 against 67 | -1.2 | [-7.6, 5.3] | [-9.9, 7.0] |

Against the streamed arm, arm B gains 22 tasks and loses none.

## What the trigger did

The design's inputs were exact counts on the saved full-cache attempts. Arm
A's own calls came out the same way.

| | Saved full-cache attempts (design input) | Arm A |
| --- | ---: | ---: |
| Attempts | 339 | 340 |
| Generation calls | 4,053 | 4,013 |
| Generated tokens per call, median | 28 | 28 |
| Calls that reach 128 generated tokens | 331 (8.2%) | 351 (8.7%) |
| Calls that reach 256 | 59 | 50 |
| Attempts with at least one firing | 174 | 176 |
| Firings per attempt, mean | 1.3 | 1.3 |
| Call of the first firing, median | 7 | 7 |

Arm A's trigger fired 429 times, and every firing found the cache above
4,096 entries and was a selection. Of the 176 attempts with a selection, 77
made one, 48 two, 25 three and 26 four or more, up to 17. The export
recomputes each attempt's expected selections from its recorded calls and
found no attempt whose recorded selections differ.

Until its first selection an attempt of arm A reads and generates from the
full cache. 81 of its 171 first attempts made no selection, and all 81 have
the transcript length and the generated-token count of the full-cache first
attempt at the same task and seed.

## Entries held

All attempts over the 57 tasks. Entries are per layer and head, and one
entry is 32 KiB of KV, so the budget is 128 MiB. Peak KV is per attempt.

| | Arm A | Arm B |
| --- | ---: | ---: |
| Attempts | 340 | 336 |
| Attempts with no eviction | 164 | 0 |
| Selections per attempt, median | 1 | 580 |
| Share of the full cache attended to, token average, mean | 96.8% | 84.7% |
| The same, median attempt | 99.6% | 85.8% |
| The same, lowest attempt | 67.2% | 61.9% |
| Transcript tokens at the end, median | 8,938 | 8,998 |
| Entries held at the end, median | 6,734 | 4,096 |
| Attempts that end at or below 4,096 entries | 1 | 310 |
| Largest cache before a selection, median | 8,307 | 6,084 |
| Largest cache before a selection, maximum | 15,858 | 9,799 |
| Peak KV, mean | 275 MiB | 192 MiB |
| Peak KV, median | 263 MiB | 190 MiB |
| Peak KV, maximum | 506 MiB | 306 MiB |
| Attempts whose peak KV exceeds 128 MiB | 339 | 336 |
| Compaction seconds per attempt, mean | 0.006 | 2.8 |

Arm A's one attempt at or below the budget was cut off by the cell's time
budget 1.2 seconds in, after 1,536 tokens. 99 of its attempts end holding
more than 8,192 entries, the most a 50% arm can hold at its target. Arm A's
largest-cache row covers the 176 attempts with a selection.

Arm B holds $\min(n, 4096)$ at the end of every attempt that was not timed
out. Its 26 other attempts were cut off by the time budget during inference
and hold 1 to 896 entries more. At the end it holds a median 45.5% of the
transcript, less than a 50% arm. Over the attempt it attended to a
token-averaged 84.7%, because the whole first transcript fits inside the
budget and nothing is evicted until the transcript passes 4,096 tokens. The
exports of the 50% arms do not carry that measurement.

At the first action both arms hold the entire system prompt and task
statement in every first attempt, against a median 90% and 99% for the
deferred 50% arms. At the end of the first attempt:

| Condition | Prompt, median | Prompt, minimum | Task statement, median | Task statement, minimum |
| --- | ---: | ---: | ---: | ---: |
| First turn deferred at 50% (reference) | 78% | 63% | 97% | 68% |
| Every turn deferred at 50% (reference) | 82% | 64% | 98% | 65% |
| Arm A | 95% | 35% | 100% | 54% |
| Arm B | 82% | 45% | 98% | 50% |

Six first attempts of arm A and two of arm B end holding under half of the
prompt. None of either arm ends under half of the task statement.

## How attempts go

Counts are attempts over the 57 tasks.

| Condition | Attempts | Opens with the listing | Rejected login | Wrong arguments | Completed | Completed and failed | Context limit | Timed out | Passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 339 | 339 | 22 | 52 | 289 | 191 | 21 | 22 | 98 |
| Streamed at 50%, never (reference) | 320 | 140 | 119 | 145 | 103 | 70 | 132 | 64 | 33 |
| First turn deferred at 50%, never (reference) | 337 | 337 | 13 | 88 | 278 | 175 | 24 | 29 | 103 |
| Every turn deferred at 50%, never (reference) | 336 | 336 | 29 | 78 | 282 | 173 | 19 | 29 | 109 |
| Arm A | 340 | 339 | 22 | 51 | 295 | 197 | 25 | 16 | 98 |
| Arm B | 336 | 336 | 22 | 58 | 277 | 179 | 24 | 32 | 98 |

Arm A's row is the full cache's row to within a few attempts. Arm B opens,
logs in and reaches the context limit like the full cache and times out
more often, 32 attempts against 22. More than half of the completed attempts
of both arms still fail, as with the full cache.

## Cost

From the shared analyses on the 38 new tasks. The last column covers all 57
tasks.

| Condition | Mean cell latency | Mean peak KV | Decode tokens per second | Attempt-seconds per passing attempt |
| --- | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 65.7 s | 325 MiB | 27.2 | 118 |
| Streamed at 50%, never (reference) | 90.4 s | 213 MiB | 25.6 | 471 |
| First turn deferred at 50%, never (reference) | 79.6 s | 170 MiB | 23.3 | 131 |
| Every turn deferred at 50%, never (reference) | 75.3 s | 185 MiB | 24.8 | 119 |
| Arm A | 65.5 s | 294 MiB | 26.9 | 116 |
| Arm B | 71.0 s | 197 MiB | 24.6 | 130 |

Arm A's mean peak KV is 31 MiB below the full cache's and its latency and
throughput are the full cache's. Arm B's mean peak KV is 128 MiB below the
full cache's, 39% less, and 12 MiB above the every-turn 50% arm's. Its cells
take 5 seconds longer than the full cache's and it decodes 10% more slowly.
Compaction itself takes a mean 2.8 seconds per attempt in arm B and 0.006 in
arm A.

On the 19 first tasks arm A decoded at 24.3 tokens per second and arm B at
21.5; the two condition groups of that run were on different nodes. Peak
total VRAM stayed at or below 23.06 GiB under the 24 GiB cap, and no cell
was infeasible or without an attempt.

## Checks that were not declared

Computed after the outcomes were seen, from the same exports.

Arm A's first attempts against the full-cache first attempt at the same task
and seed, split by whether arm A made a selection:

| Arm A first attempts | Count | Same transcript length and generated tokens | Same outcome | Arm A passes | Full cache passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| No selection | 81 | 81 | 81 | 25 | 25 |
| At least one selection | 90 | 18 | 83 | 27 | 26 |

Where the trigger never fired, arm A's first attempt has the full-cache
attempt's length and outcome in every cell. Where it fired, the transcripts
differ in length in 72 of 90 cells and the outcome still agrees in 83. The
seven that differ split four to three. This is one arm against one
reference at matched seeds, not a test of whether a selection is harmless.

## Execution

The source pin is `728a8e3`, with its own managed runtime. Setup,
qualification and the smoke run ran on December 4, 2026 from 13:33 to 14:30
EST and passed before the first run started.

- Setup: the runtime was built for the new source, and the staging digests
  of the new and the earlier studies verified under it.
- Qualification: 127 in-process tests passed with none skipped, including
  the reference-schedule tests against the pinned selectors, which had
  passed only on CPU before. The resume test and the live checks passed.
- Smoke run, 6 cells and 11 attempts on two tasks, kept outside the study:
  the declared gates held with no violation. In arm A on `23cf851_2` the
  calls generated 21, 26, 82, 220 and 16 tokens, and the one recorded
  selection is the predicted one, from 6,462 entries to 4,096 at the 128th
  generated token of the fourth call. Both arm A first attempts match the
  saved full-cache attempts token for token, 8,620 and 6,604 tokens. Arm B
  ended at 4,096 entries in all four attempts. The unchanged arm matched the
  reference study through 11,322 tokens on one cell and through 6,855 on the
  other, where a tool observation listed the same words in another order.

The first run's two condition groups ran from 14:59 to 16:57 EST on December
4 and the second's from 04:16 to 06:39 EST on December 5, on node-local
storage with one launch each. Both were scored offline and analyzed
together. Neither guard tripped. The largest ten-cell medians the guards
logged were 1.33 seconds of reset, 1.43 of tool time and 0.12 of trajectory
save in the first run, and 1.25, 1.77 and 0.24 in the second. Of the 676
attempts, 572 completed, 49 reached the context limit, 48 timed out and 7
ended at the protocol's failure limit. The largest budget overshoot of a
cell is 0.03 seconds. The workers used 7.1 GPU-hours and the qualification
and smoke run 0.5, against the design's estimate of 9 to 10.

The compact evidence holds the hashes, digests, comparisons and per-arm
measurements.

## Limits

- "As published" covers the trigger and the kind of budget. The arms run in
  the hybrid backend with Qwen3.5-9B on AppWorld, not in the paper's engine,
  models or benchmarks, and the pinned engine does not support this model.
  The paper does not say whether its counter restarts each turn; this study
  follows the pinned engine.
- Arm A's result is specific to an agent whose turns are short. A median
  call generates 28 tokens and 8.7% reach the trigger. With longer turns,
  for instance with thinking enabled, the trigger would fire more often.
  That configuration was not run.
- An unresolved comparison is not evidence of equality. G5 does not show
  that holding 4,096 entries is free, and G4 does not show that a fixed
  budget equals a proportional one.
- Arm B bounds the cache between turns, not peak memory. It holds a block
  whole while reading it, a median 6,084 entries and at most 9,799 before a
  selection, and every attempt peaks above the budget's 128 MiB.
- One budget. 4,096 entries are 46% of the median final transcript and the
  whole first transcript fits inside them. A tighter budget was not run
  here.
- The new arms ran from a later source and at a later time than the
  reference arms. Outcomes depend on wall-clock speed, so decode throughput
  is reported by arm.
- The reference outcomes on all 57 tasks were known when the study was
  declared. The 57 tasks belong to 19 families and the 38 new ones are
  further variants of the first 19.
- R-KV and StreamingLLM under the published schedule are not run. One
  device type, one model and the dev split.
- An entry budget departs from the contract's retention definition. The
  study is outside the main experiment matrix. One contributor authorized it
  and the team has not reviewed it.

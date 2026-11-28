# Qwen3.5-9B on the RTX A6000: when to evict, on 57 tasks

The two eviction-schedule studies finished, so the declared analysis E1 to
E6 can be reported. One of the six comparisons is supported after the Holm
adjustment and five are unresolved. Intervals in this summary are family
intervals.

- On the 38 new tasks, compacting the first turn once after it is read whole,
  with no rebuild, solves 46 of 114 task-seed cells against 18 for the
  default schedule, +24.6 points [12.3, 37.7]. E1 is supported. Sixteen
  tasks gain and none loses.
- Deferring every turn instead of the first solves 71 of 171 cells against
  67, +2.3 points [-4.7, 9.4]. E2 is unresolved.
- A fixed rebuild on top of the deferred first turn solves 60 cells against
  67 without it, -4.1 points [-12.9, 2.9]. E3 is unresolved, so these
  studies give no evidence that a rebuild adds success once the first turn
  is read whole. That is not evidence that it adds none.
- Every turn deferred with no rebuild solves 71 cells against 62 for the
  full cache and 52 for the dynamic rebuild. Both differences are
  unresolved; against the dynamic rebuild the task interval excludes zero
  and the family interval does not.
- The new arms decoded more slowly than the never and full-cache reference
  arms, so the wall-clock budget bought them less work.
- The default schedule is this backend's own. The pinned engine and the
  AgentKV reference experiments do not evict while a block is read, so E1
  measures the cost of per-chunk eviction, not of AgentKV as published. See
  [Limits](#limits).

[Compact evidence](a6000-dev57-schedule.json) |
[Declared design](a6000-schedule-design.md) |
[Corrected protected-prompt control](a6000-dev57-prompt-budget.md) |
[Rebuild before the first action](a6000-dev19-prefill.md)

## Outcomes

The [first](../../../configs/qwen9b/a6000/dev19-schedule-v1.json) and
[second](../../../configs/qwen9b/a6000/dev38-schedule-v1.json)
configurations ran unchanged: three AgentKV conditions on the 19 and the 38
dev tasks and one R-KV condition on the 19, seeds 17, 29 and 31, 570 cells
and 1,111 attempts. Retention is 50% throughout. Reference rows come from
the cohort's reference arms and the prompt-budget studies. Counts are cells,
out of 171 for all 57 tasks and out of 114 for the 38 new ones.

| Condition | Oracle of 171 | First attempt of 171 | Oracle of 114 | First attempt of 114 | Attempts | Passing attempts | Attempts rebuilt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 62 | 51 | 42 | 35 | 339 | 98 | 0 |
| Streamed, never (reference) | 28 | 19 | 18 | 12 | 320 | 33 | 0 |
| Streamed, fixed (reference) | 48 | 36 | 31 | 24 | 332 | 66 | 275 |
| Streamed, dynamic (reference) | 52 | 38 | 32 | 23 | 333 | 65 | 277 |
| Same entry count as a held prompt, never (reference) | 54 | 40 | 36 | 29 | 328 | 80 | 0 |
| First turn deferred, never | 67 | 51 | 46 | 36 | 337 | 103 | 0 |
| Every turn deferred, never | 71 | 57 | 45 | 37 | 336 | 109 | 0 |
| First turn deferred, fixed | 60 | 50 | 42 | 34 | 336 | 100 | 333 |

"Streamed" is the hybrid backend's default schedule, which compacts after
every 128-token chunk. The pinned Mini-SGLang engine has no such schedule
(see [Limits](#limits)). On the 19 first tasks only, out of 57 cells:

| Condition | Oracle | First attempt | Attempts | Passing attempts |
| --- | ---: | ---: | ---: | ---: |
| AgentKV, rebuild before the first action (reference) | 21 | 15 | 112 | 32 |
| AgentKV, first turn deferred, never | 21 | 15 | 112 | 32 |
| R-KV, streamed, never (reference) | 0 | 0 | 91 | 0 |
| R-KV, rebuild before the first action (reference) | 6 | 6 | 99 | 8 |
| R-KV, every turn deferred, never | 12 | 11 | 102 | 17 |

## The six declared comparisons

Differences are in oracle success, in percentage points, paired by task and
seed, with the paired task bootstrap and the family interval (10,000 draws).
E1 is over the 38 new tasks and the others over all 57. The Holm p-values
adjust across the six. A comparison is supported when both intervals exclude
zero, and E1 and E2 only in the expected positive direction. A p-value of
0.0006 is the floor of 10,000 draws times six. The analysis script was
committed with the design before any schedule arm had run and ran unchanged;
its hash is in the compact evidence.

| | Comparison | Difference | Task interval | Family interval | Holm p | Outcome |
| --- | --- | ---: | --- | --- | ---: | --- |
| E1 | First turn deferred never minus streamed never | +24.6 | [14.9, 35.1] | [12.3, 37.7] | 0.0006 | Supported |
| E2 | Every turn deferred never minus first turn deferred never | +2.3 | [-4.1, 8.8] | [-4.7, 9.4] | 0.706 | Not supported: unresolved |
| E3 | First turn deferred fixed minus first turn deferred never | -4.1 | [-11.1, 2.3] | [-12.9, 2.9] | 0.706 | Unresolved |
| E4 | Every turn deferred never minus full cache | +5.3 | [-2.3, 12.9] | [-4.1, 14.6] | 0.706 | Unresolved |
| E5 | Every turn deferred never minus streamed dynamic | +11.1 | [1.2, 20.5] | [-1.2, 24.0] | 0.419 | Unresolved |
| E6 | First turn deferred fixed minus streamed fixed | +7.0 | [-2.3, 16.4] | [-2.9, 17.5] | 0.614 | Unresolved |

The design said E1 and E3 decide the reading. E1 is supported, so the
first-turn result holds on tasks that did not produce it. The design expected
about 40 of 114 cells and the arm solved 46. E3 is unresolved, and by the
declared rule that is no evidence that a rebuild adds success once the first
turn is read whole, and no evidence that it adds none. E2 is unresolved, the
outcome the design called most probable; it does not show that later turns
are unaffected. E4 to E6 place the schedules against the full cache and the
rebuild arms, and none is resolved.

Reported descriptively, as declared, with task and family intervals:

| | First attempt, 57 tasks | Oracle, 19 first tasks | Oracle, 38 new tasks |
| --- | --- | --- | --- |
| E1 | +18.7 [11.7, 26.9] [9.4, 29.8] | +19.3 [7.0, 33.3] [5.3, 33.3] | +24.6 [14.9, 35.1] [12.3, 37.7] |
| E2 | +3.5 [-3.5, 10.5] [-3.5, 10.5] | +8.8 [-1.8, 19.3] [-1.8, 19.3] | -0.9 [-8.8, 6.1] [-8.8, 6.1] |
| E3 | -0.6 [-7.0, 5.3] [-5.8, 3.5] | -5.3 [-19.3, 5.3] [-19.3, 5.3] | -3.5 [-11.4, 3.5] [-10.5, 1.8] |
| E4 | +3.5 [-4.1, 11.1] [-4.7, 11.1] | +10.5 [-5.3, 28.1] [-5.3, 26.3] | +2.6 [-5.3, 10.5] [-6.1, 10.5] |
| E5 | +11.1 [0.6, 21.6] [-1.8, 24.0] | +10.5 [-10.5, 29.8] [-10.5, 29.8] | +11.4 [1.8, 21.9] [0.0, 23.7] |
| E6 | +8.2 [-0.6, 17.0] [-2.3, 18.7] | +1.8 [-12.3, 17.5] [-12.3, 17.5] | +9.6 [-2.6, 21.9] [-0.9, 21.9] |

E1 over all 57 tasks is +22.8 [14.6, 31.6] [11.1, 35.7], 67 cells against
28. The gain of every-turn deferral over first-turn deferral sits on the 19
first tasks, 26 cells against 21, and is absent on the 38 new ones, 45
against 46.

The other comparisons the analysis script listed before any outcome, in
oracle success over the 57 tasks with task and family intervals:

| Comparison | Cells | Difference | Task interval | Family interval |
| --- | --- | ---: | --- | --- |
| First turn deferred never minus full cache | 67 against 62 | +2.9 | [-3.5, 9.9] | [-5.3, 14.6] |
| First turn deferred never minus streamed dynamic | 67 against 52 | +8.8 | [0.6, 17.5] | [-2.3, 19.9] |
| First turn deferred never minus streamed fixed | 67 against 48 | +11.1 | [3.5, 19.3] | [1.8, 21.6] |
| First turn deferred never minus same entry count never | 67 against 54 | +7.6 | [0.6, 15.2] | [-1.2, 19.9] |
| Every turn deferred never minus streamed never | 71 against 28 | +25.1 | [17.0, 33.9] | [13.5, 38.0] |
| Every turn deferred never minus streamed fixed | 71 against 48 | +13.5 | [5.3, 21.6] | [2.9, 23.4] |

The rebuild's gain with the first turn deferred minus its gain when
streamed, the two-by-two of schedule and rebuild: -4.1 points against +11.7,
a difference of -15.8 [-26.9, -5.3] [-29.8, -4.1] over the 57 tasks, -14.9
[-28.9, -2.6] [-27.2, -4.4] on the 38 new tasks and -17.5 [-38.6, 0.0]
[-38.6, 0.0] on the 19 first. It has no declared criterion. The fixed
rebuild gains less after a deferred first turn than after a streamed one.
That is consistent with a rebuild that mostly repairs the first selection,
which is an interpretation: no arm isolates it.

On the 19 first tasks, the rerun first-turn arm minus the earlier
rebuild-before-the-first-action arm is 0.0 [0.0, 0.0]. R-KV with every turn
deferred solves 12 of 57 cells against 0 streamed, +21.1 [7.0, 36.8]
[7.0, 38.6], and against 6 with the earlier rebuild, +10.5 [-8.8, 31.6]
[-8.8, 31.6].

## What stayed cached

At the first action, medians over the 171 first attempts of each arm. The
share is fixed by the first transcript and the first selection, so the three
AgentKV schedule arms have the same values. The first row is the symptom arm
of the controls studies, the only streamed 50% arm with the measurement, and
it carries none of the task instruction.

| Condition | Prompt, median | Prompt, minimum | Task instruction, median | Task instruction, minimum |
| --- | ---: | ---: | ---: | ---: |
| Streamed 50% (reference) | 39% | | | |
| Same entry count as a held prompt, never (reference) | 74% | 72% | 95% | 65% |
| First turn or every turn deferred | 90% | 88% | 99% | 83% |
| R-KV, every turn deferred, 19 tasks | 81% | 78% | 100% | 99% |

No first attempt of a schedule arm holds under half of either. At the end of
an attempt the schedule arms hold their target or one entry more, the same
as the unscheduled arms of this source, in all but eight attempts. Those
eight were cut off by the budget before the block being read was compacted
and held 6 to 896 entries more.

The cost of the schedule is the block held whole while it is read. Entries
are per layer and head.

| Condition | Deferred compactions per attempt, median | Largest deferred block, median | Largest deferred block, maximum | Entries held before a compaction, median | Entries held before a compaction, maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| First turn deferred, never | 1 | 3,354 | 3,393 | 4,609 | 8,245 |
| Every turn deferred, never | 10 | 3,356 | 7,074 | 4,725 | 10,923 |
| First turn deferred, fixed | 1 | 3,354 | 3,393 | 6,978 | 10,618 |

The fixed arm's rebuild holds the whole transcript before it is compacted
again, which is the larger figure in its row. The context limit is 16,384
tokens, so a 50% arm holds up to 8,192 entries at its target.

## How attempts go

Counts are attempts over the 57 tasks.

| Condition | Attempts | Opens with the listing | Rejected login | Wrong arguments | Completed | Completed and failed | Context limit | Timed out | Passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 339 | 339 | 22 | 52 | 289 | 191 | 21 | 22 | 98 |
| Streamed, never (reference) | 320 | 140 | 119 | 145 | 103 | 70 | 132 | 64 | 33 |
| Streamed, fixed (reference) | 332 | 147 | 49 | 99 | 160 | 94 | 116 | 51 | 66 |
| Streamed, dynamic (reference) | 333 | 148 | 44 | 93 | 153 | 88 | 116 | 52 | 65 |
| Same entry count as a held prompt, never (reference) | 328 | 282 | 83 | 120 | 257 | 177 | 21 | 42 | 80 |
| First turn deferred, never | 337 | 337 | 13 | 88 | 278 | 175 | 24 | 29 | 103 |
| Every turn deferred, never | 336 | 336 | 29 | 78 | 282 | 173 | 19 | 29 | 109 |
| First turn deferred, fixed | 336 | 336 | 17 | 74 | 269 | 169 | 25 | 36 | 100 |

Every attempt of the three schedule arms opens with the API listing, as
every full-cache attempt does and 140 of 320 streamed attempts do. Rejected
logins fall from 119 attempts to 13, 29 and 17, and attempts that reach the
context limit from 132 to 24, 19 and 25. The schedule arms complete and pass
about as often as the full cache. More than half of their completed attempts
still fail, as with the full cache.

## Cost

From the shared analyses on the 38 new tasks. The last column covers all 57
tasks.

| Condition | Seconds per rebuild | Share of cell budget | Mean cell latency | Mean peak KV | Decode tokens per second | Attempt-seconds per passing attempt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | | | 65.7 s | 325 MiB | 27.2 | 118 |
| Streamed, never (reference) | | | 90.4 s | 213 MiB | 25.6 | 471 |
| Streamed, fixed (reference) | 4.1 | 5.5% | 88.7 s | 277 MiB | 25.6 | 229 |
| Streamed, dynamic (reference) | 4.3 | 5.8% | 91.6 s | 275 MiB | 23.2 | 236 |
| Same entry count as a held prompt, never (reference) | | | 83.5 s | 183 MiB | 22.1 | 182 |
| First turn deferred, never | | | 79.6 s | 170 MiB | 23.3 | 131 |
| Every turn deferred, never | | | 75.3 s | 185 MiB | 24.8 | 119 |
| First turn deferred, fixed | 3.6 | 5.8% | 82.5 s | 227 MiB | 22.9 | 142 |

The schedule arms' mean peak KV is below the streamed never arm's although
they hold whole blocks while reading. Their attempts reach the context limit
19 to 25 times against 132, so their transcripts are shorter. No peak-memory
saving is claimed for a scheduled arm from its retention, as the design
stated. The largest peak KV of any attempt is 258 MiB with the first turn
deferred and no rebuild, 341 MiB with every turn deferred and 332 MiB with
the fixed rebuild.

Every requested rebuild was admitted, 110 on the first tasks and 223 on the
new ones. One of them ended when the cell budget expired during it and
counts as a failed attempt. Peak total VRAM stayed at or below 23.06 GiB
under the 24 GiB cap and no cell was infeasible. Compaction takes a mean 1.8
to 2.0 seconds per attempt in the AgentKV arms and 16.5 seconds in the R-KV
arm, which decodes at 14.9 tokens per second.

The schedule arms decoded at 22.9 to 24.8 tokens per second on the new tasks
against 25.6 for the streamed never and fixed arms and 27.2 for the full
cache. That bears on E1, E4 and E6, in each case against the new arm. In E5
the order is reversed: the dynamic arm decoded at 23.2 and the every-turn
arm at 24.8. E2 and E3 compare arms of the same source and run.

## Checks that were not declared

Computed after the outcomes were seen, from the same exports.

The rerun first-turn arm and the earlier rebuild-before-the-first-action
arm have the same oracle outcome in each of the 57 cells of the 19 first
tasks, not only the same task means. In 55 of the 57 first attempts the two
arms also have the same transcript length and number of generated tokens. In
the smoke run both compared first attempts matched token for token. Deferring
the first turn's compaction therefore reproduces that arm without spending
the attempt's one rebuild, and the 19 first tasks add no independent
evidence for E1, as the design anticipated.

## Execution

The source pin is `9033d07`, with its own managed runtime. Setup,
qualification and the smoke run ran on November 26, 2026 and passed before
the first study started.

- Setup: the runtime's packages match the reference runtime, and the
  staging digests of the new and the earlier studies verified under the new
  source.
- Qualification: 88 in-process tests passed, including all 19 of the
  eviction-schedule tests with none skipped. The six that need the pinned
  selectors ran for the first time: one selection over a deferred first turn
  keeps exactly the entries a rebuild of the same turn keeps, and every-turn
  deferral holds the target at every decoded token. The resume test and the
  live checks passed.
- Smoke run, 10 cells and 18 attempts on two tasks, kept outside the
  studies: the four declared conditions held. The first-turn arm matched the
  rebuild-before-the-first-action arm token for token on both cells, 7,320
  and 6,874 tokens. The unchanged arm matched the reference study through
  11,322 tokens on one cell and through 6,855 on the other, where a tool
  observation listed the same values in another order.

The first study ran four condition groups from 17:49 to 19:47 EST on
November 26 and the second three groups from 20:14 to 23:24, on node-local
storage with one launch each. Both were scored offline and analyzed
together. Neither guard tripped. The largest ten-cell medians the guards
logged were 1.27 seconds of reset, 1.26 of tool time and 0.14 of trajectory
save in the first study, and 1.26, 2.42 and 0.12 in the second. Of the 1,111
attempts, 891 completed, 71 reached the context limit, 130 timed out and 19
ended at the protocol's failure limit. The largest budget overshoot of a
cell is 0.18 seconds.

Six attempts spent 19.6 to 99.6 seconds in tool calls, all charged to the
cell budget. One of them passed and the other five cells were not solved.
The compact evidence holds the hashes, digests, comparisons and per-arm
measurements.

## Limits

- The streamed schedule exists only in the hybrid backend. A source check on
  November 28, 2026, at the pinned revisions and without running the
  Mini-SGLang backend, found three things. The pinned engine never evicts
  between prefill chunks. This repository's Mini-SGLang backend reads a block
  whole and evicts first after the turn's first generated token. The AgentKV
  reference experiments evict every 128 generated tokens to an absolute
  entry budget. E1 therefore measures what per-chunk eviction costs in this
  backend, not a loss of AgentKV as published or as the pinned engine runs
  it. Every-turn deferral is the arm closest to the Mini-SGLang backend, and
  no arm reproduces the reference experiments' schedule or budget. The
  rebuild gains of the streamed arms, here and in the earlier records of
  this cohort, were measured under this schedule
  ([backend note](../../hybrid-backend.md#state-and-compaction-contract)).
- E1 compares arms from two sources and two dates. The new arm decoded more
  slowly, which counts against it, and its transcripts match the earlier
  rebuild arm where that was checked.
- First-turn deferral changes when the first selection runs, and with it
  what is held at the first action: 90% of the prompt against 39%. These
  studies do not separate the timing from the content it happens to keep.
- An unresolved comparison is not evidence of equality. E2 in particular
  does not show that later turns are unaffected, and E3 does not show that a
  rebuild is unnecessary.
- A scheduled arm exceeds its retention target while it reads a block. For
  the first turn that is about 3,354 entries per layer and head.
- The every-turn schedule defers prefill only. Decoding still evicts token
  by token.
- The reference arms carry no retention measurement.
- The 57 tasks belong to 19 families and the 38 new ones are further
  variants of the first 19. One device type, one model, the dev split, one
  retention level and 128-token chunks.
- These studies are outside the main experiment matrix. One contributor
  authorized them and the team has not reviewed them.

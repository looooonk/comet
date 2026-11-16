# Qwen3.5-9B on the RTX A6000: the corrected protected-prompt control on 57 tasks

The two prompt-budget studies finished, so the declared analysis D1 to D6
over the 57 dev tasks can be reported. Three of the six comparisons are
supported after the Holm adjustment, two are unresolved, and D1, which
expected pinning to beat an unpinned arm of the same size, found the
reverse. Intervals in this summary are family intervals.

- At the same entry count, pinning the system prompt without a rebuild
  solves 35 of 171 task-seed cells against 54 with nothing pinned, -11.1
  points [-21.1, -2.3]. D1 expected a positive difference and is not
  supported.
- A rebuild on top of the pinned prompt solves 53 cells against 35, +10.5
  points [2.3, 20.5].
- The arm with the same entry count, nothing pinned and no rebuild solves 54
  cells against 28 for the 50% arm, +15.2 points [4.7, 26.9]. It holds about
  337 more entries per layer and head and evicts nothing during the system
  turn. Its differences from the fixed rebuild (48), the dynamic rebuild
  (52) and the full cache (62) are unresolved.
- Counting the prompt outside the budget removed most of the earlier
  confound and not all of it. The pinned arms hold a median 65% of the task
  instruction at the first action and the unpinned arm 95%.

[Compact evidence](a6000-dev57-prompt-budget.json) |
[Declared design](a6000-controls-design.md) |
[Controls on 57 tasks](a6000-dev57-controls.md) |
[Reference arms on the 38 tasks](a6000-dev38-recovery.md)

## Outcomes

The [first](../../../configs/qwen9b/a6000/dev19-prompt-budget-v1.json) and
[second](../../../configs/qwen9b/a6000/dev38-prompt-budget-v1.json)
configurations ran unchanged: three AgentKV conditions on the 19 and the 38
dev tasks, seeds 17, 29 and 31, 513 cells and 980 attempts. The two pinned
conditions keep all 673 prompt entries and half the entries of the later
tokens. The third has the same target and lets AgentKV choose among all
entries, so nothing is evicted until the transcript passes the prompt's
length. Reference rows come from the cohort's reference arms and controls
studies. Counts are cells, out of 171 for all 57 tasks and out of 114 for
the 38 new ones.

| Condition | Oracle of 171 | First attempt of 171 | Oracle of 114 | First attempt of 114 | Attempts | Passing attempts | Attempts rebuilt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 62 | 51 | 42 | 35 | 339 | 98 | 0 |
| AgentKV 50% never (reference) | 28 | 19 | 18 | 12 | 320 | 33 | 0 |
| AgentKV 50% fixed (reference) | 48 | 36 | 31 | 24 | 332 | 66 | 275 |
| AgentKV 50% dynamic (reference) | 52 | 38 | 32 | 23 | 333 | 65 | 277 |
| Pinned inside the budget, never (reference) | 9 | 6 | 5 | 3 | 316 | 10 | 0 |
| Pinned inside the budget, fixed (reference) | 60 | 49 | 41 | 34 | 334 | 88 | 331 |
| Pinned outside the budget, never | 35 | 32 | 22 | 20 | 319 | 57 | 0 |
| Pinned outside the budget, fixed | 53 | 47 | 35 | 32 | 333 | 77 | 330 |
| Same entry count, nothing pinned, never | 54 | 40 | 36 | 29 | 328 | 80 | 0 |

## The six declared comparisons

Differences are in oracle success, in percentage points, paired by task and
seed over the 57 tasks, with the paired task bootstrap and the family
interval (10,000 draws). The Holm p-values adjust across the six. A
comparison is supported when both intervals exclude zero, and D1 and D2 only
in the expected positive direction. A p-value of 0.0006 is the floor of
10,000 draws times six. The analysis script was written before any outcome
existed and ran unchanged; its hash is in the compact evidence.

| | Comparison | Difference | Task interval | Family interval | Holm p | Outcome |
| --- | --- | ---: | --- | --- | ---: | --- |
| D1 | Pinned outside never minus same count unpinned | -11.1 | [-19.3, -3.5] | [-21.1, -2.3] | 0.025 | Not supported: negative |
| D2 | Pinned outside never minus never | +4.1 | [-3.5, 11.7] | [-4.7, 14.0] | 0.383 | Not supported: unresolved |
| D3 | Pinned outside fixed minus pinned outside never | +10.5 | [4.1, 18.1] | [2.3, 20.5] | 0.025 | Supported |
| D4 | Fixed minus pinned outside never | +7.6 | [-0.6, 16.4] | [-4.1, 18.1] | 0.362 | Unresolved |
| D5 | Same count unpinned minus never | +15.2 | [7.6, 23.4] | [4.7, 26.9] | 0.021 | Supported |
| D6 | Pinned outside never minus full cache | -15.8 | [-23.4, -9.4] | [-26.9, -6.4] | 0.0006 | Supported |

The design said D1 and D3 decide the reading. D3 is supported and D1 is not,
so by the declared rule a rebuild restores more than a pinned prompt and a
half share of the later tokens. No comparison shows a gain from pinning: D1
is negative and D2 is unresolved, while the arm without pinning gains 15.2
points over the 50% arm (D5). The reading needs the qualification below,
because the pinned arms still held less of the task instruction.

Reported descriptively, as declared, with task and family intervals:

| | First attempt, 57 tasks | Oracle, 19 first tasks | Oracle, 38 new tasks |
| --- | --- | --- | --- |
| D1 | -4.7 [-12.3, 2.9] [-15.2, 4.7] | -8.8 [-22.8, 3.5] [-21.1, 3.5] | -12.3 [-22.8, -3.5] [-24.6, -2.6] |
| D2 | +7.6 [0.0, 15.8] [-1.8, 18.7] | +5.3 [-7.0, 19.3] [-7.0, 17.5] | +3.5 [-5.3, 13.2] [-5.3, 14.0] |
| D3 | +8.8 [2.3, 16.4] [1.2, 18.1] | +8.8 [-1.8, 19.3] [-1.8, 19.3] | +11.4 [3.5, 21.1] [2.6, 22.8] |
| D4 | +2.3 [-7.0, 11.7] [-9.4, 13.5] | +7.0 [-3.5, 17.5] [-3.5, 17.5] | +7.9 [-4.4, 19.3] [-7.0, 21.1] |
| D5 | +12.3 [4.7, 20.5] [1.2, 24.6] | +14.0 [1.8, 26.3] [1.8, 26.3] | +15.8 [5.3, 27.2] [3.5, 28.1] |
| D6 | -11.1 [-18.1, -4.7] [-20.5, -2.9] | -12.3 [-21.1, -3.5] [-21.1, -3.5] | -17.5 [-28.1, -7.9] [-31.6, -6.1] |

Each new pinned arm against its inside-budget counterpart, in oracle success
over the 57 tasks with the family interval: without a rebuild +15.2
[2.9, 30.4], 35 cells against 9, and with the fixed rebuild -4.1
[-15.2, 4.7], 53 against 60. The analysis script also listed these before
any outcome: pinned outside fixed minus full cache -5.3 [-12.9, 2.3], pinned
outside fixed minus fixed +2.9 [-8.2, 14.0], same count unpinned minus full
cache -4.7 [-10.5, 0.0], same count unpinned minus pinned inside never +26.3
[12.3, 42.7], pinned outside never minus the symptom trigger -8.2
[-16.4, -0.6] and pinned outside never minus dynamic -9.9 [-23.4, 2.9].

## What stayed cached

Medians over the 171 first attempts of each arm. The fifth turn is the first
action after the fixed trigger's rebuild. The first row is the symptom arm
of the controls studies, the only unpinned 50% arm with the measurement. Its
last turn follows a rebuild in most first attempts.

| Condition | Prompt, first action | Prompt, fifth turn | Prompt, last turn | Task instruction, first action | Task instruction, fifth turn | Task instruction, last turn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unpinned 50% (reference) | 39% | 38% | 75% | | | |
| Pinned inside the budget (reference) | 100% | 100% | 100% | | | |
| Pinned outside the budget, never | 100% | 100% | 100% | 65% | 65% | 65% |
| Pinned outside the budget, fixed | 100% | 100% | 100% | 65% | 99% | 99% |
| Same entry count, nothing pinned, never | 74% | 71% | 70% | 95% | 94% | 93% |

The reference arms carry no measurement of the task instruction. On the two
tasks of the [smoke run](a6000-controls-design.md) the inside-budget arm
held 6% and 19% of it and the unpinned 50% arm 67% and 86%.

The share at the first action is fixed by the first transcript, so it is one
value per task. The pinned arms hold less of the instruction than the
unpinned arm on all 57 tasks. They hold under half of it on 21 tasks, with a
minimum of 34%, and the unpinned arm never holds under 65%. Instructions are
12 to 62 tokens long. The 21 tasks have a median of 47 tokens and the other
36 a median of 17.

The cause follows from the target rule and was not measured separately. The
instruction starts ten tokens after the 673-token prompt and the engine
compacts after every 128-token chunk. At the first compaction past the
prompt the transcript is 768 tokens and both accountings keep 721 entries.
With the prompt pinned, only the 95 later tokens can give up entries, so 47
of them are evicted there. The unpinned arm may evict prompt entries
instead and keeps 74% of the prompt. Holding all 673 prompt entries
therefore takes about 175 entries from the later content, and the
instruction is the first of it to be compacted.

At the end of an attempt the three arms hold a median 53.9%, 53.8% and
53.5% of the transcript's entries against the nominal 50%, a median 337
more per layer and head. One attempt of the pinned fixed arm ended during
its rebuild and held every entry.

## How attempts go

Counts are attempts over the 57 tasks.

| Condition | Attempts | Opens with the listing | Rejected login | Wrong arguments | Completed | Completed and failed | Context limit | Passed | Calls every required API | Mean share of required APIs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | 339 | 339 | 22 | 52 | 289 | 191 | 21 | 98 | 70 | 70% |
| AgentKV 50% never (reference) | 320 | 140 | 119 | 145 | 103 | 70 | 132 | 33 | 28 | 44% |
| AgentKV 50% fixed (reference) | 332 | 147 | 49 | 99 | 160 | 94 | 116 | 66 | 42 | 50% |
| Pinned inside the budget, never (reference) | 316 | 314 | 1 | 32 | 244 | 234 | 16 | 10 | 2 | 42% |
| Pinned inside the budget, fixed (reference) | 334 | 332 | 9 | 71 | 265 | 177 | 22 | 88 | 54 | 66% |
| Pinned outside the budget, never | 319 | 264 | 7 | 102 | 255 | 198 | 10 | 57 | 47 | 65% |
| Pinned outside the budget, fixed | 333 | 269 | 15 | 102 | 264 | 187 | 13 | 77 | 54 | 68% |
| Same entry count, nothing pinned, never | 328 | 282 | 83 | 120 | 257 | 177 | 21 | 80 | 64 | 67% |

Counting the prompt outside the budget restored work on the task. The
pinned arm without a rebuild calls every required API in 47 attempts where
the inside-budget arm did in 2, and its mean share of required APIs is 65%
against 42%. It still logs in correctly, with 7 attempts rejected against
119 in the 50% arm. Its attempts finish as often as the unpinned arm's, 255
against 257, and pass less often, 57 against 80.

The unpinned arm with the same entry count breaks the login rule in 83
attempts and reaches the context limit in 21, against 132 for the 50% arm.

## Follow-ups that were not declared

These were computed after the outcomes were seen and are descriptive.

The unpinned arm with the same entry count against the rebuild arms, in
oracle success over the 57 tasks with task and family intervals: minus fixed
+3.5 [-5.3, 12.3] [-7.6, 13.5], minus dynamic +1.2 [-8.2, 11.1]
[-12.9, 14.0], and pinned outside fixed minus it -0.6 [-6.4, 5.3]
[-5.9, 5.3]. All three are unresolved.

D1 split by how much of the instruction the pinned arm holds at the first
action:

| Tasks | Cells | Pinned outside never | Same count unpinned | Pinned outside fixed | Never (reference) | Full cache (reference) | D1 within the group |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Under half held, 21 tasks | 63 | 5 | 13 | 15 | 1 | 14 | -12.7 [-27.0, -1.6] [-22.9, -3.3] |
| At least half held, 36 tasks | 108 | 30 | 41 | 38 | 27 | 48 | -10.2 [-20.4, -0.9] [-23.7, 0.9] |

The gap to the unpinned arm is about the same in both groups, so a low share
of the instruction does not by itself account for D1. The first group has
the long instructions and is harder for every arm, the full cache included.
First
attempts of the pinned arm without a rebuild pass 4 times in 63 where under
half the instruction is held and 28 times in 108 elsewhere.

An interpretation, not a finding. The two arms measured to hold most of both
the prompt and the instruction when the agent acts solve 53 and 54 cells
against 62 for the full cache. The arm that holds the whole prompt and a
median 65% of the instruction solves 35, and the 50% arm, which holds a
median 39% of the prompt, solves 28. The arms differ in other ways as well,
no arm varies one of the two alone, and the instruction was not measured in
the reference arms.

## Cost

From the shared analyses on the 38 new tasks. The last column covers all 57
tasks.

| Condition | Seconds per rebuild | Share of cell budget | Mean cell latency | Mean peak KV | Decode tokens per second | Attempt-seconds per passing attempt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache, two attempts (reference) | | | 65.7 s | 325 MiB | 27.2 | 118 |
| AgentKV 50% never (reference) | | | 90.4 s | 213 MiB | 25.6 | 471 |
| AgentKV 50% fixed (reference) | 4.1 | 5.5% | 88.7 s | 277 MiB | 25.6 | 229 |
| AgentKV 50% dynamic (reference) | 4.3 | 5.8% | 91.6 s | 275 MiB | 23.2 | 236 |
| Pinned inside the budget, never (reference) | | | 75.9 s | 157 MiB | 23.1 | 1,248 |
| Pinned inside the budget, fixed (reference) | 3.3 | 5.2% | 84.8 s | 223 MiB | 25.3 | 164 |
| Pinned outside the budget, never | | | 88.5 s | 167 MiB | 20.3 | 262 |
| Pinned outside the budget, fixed | 3.8 | 6.1% | 92.2 s | 226 MiB | 20.5 | 198 |
| Same entry count, nothing pinned, never | | | 83.5 s | 183 MiB | 22.1 | 182 |

Every requested rebuild was admitted, 111 on the first tasks and 219 on the
new ones, and peak total VRAM stayed at or below 23.06 GiB. No cell was
infeasible. The unpinned arm's mean peak KV is below the 50% arm's although
it holds more entries per token. Its attempts reach the context limit 21
times against 132.

The new arms decoded at 20.3 to 22.1 tokens per second on the new tasks
against 25.6 for the never and fixed reference arms and 27.2 for the full
cache, so the wall-clock budget bought them less work. That bears on D2, D4,
D5 and D6, in each case against the new arm. D1 and D3 compare arms of the
same source and run. On the first tasks the pinned arm without a rebuild
decoded at 23.1 tokens per second and the unpinned arm at 21.5, the reverse
order of the new tasks, and D1 is negative on both parts.

## Execution

Three condition groups per study ran on November 15 and 16, 2026 from source
`c49fb91` on node-local storage, one launch each, were scored offline and
analyzed together. Neither guard tripped. The largest rolling ten-cell
medians were 1.58 seconds of reset, 2.08 of tool time and 0.14 of trajectory
save in the first study, and 1.49, 3.60 and 0.17 in the second. Of the 980
attempts, 776 completed, 44 reached the context limit, 145 timed out and 15
ended at the protocol's failure limit.

Four attempts of the pinned arms spent 52 to 104 seconds in tool calls,
three of them on one task. Two attempts of the unpinned arm spent 18.2 and
6.3 seconds saving a trajectory. All are charged to the cell budget. No new
arm solved any of the five task-seed pairs involved, so each contributes
zero to the differences among the new arms. The compact evidence holds the
hashes, digests, comparisons and per-arm measurements.

## Limits

- D1 compares arms with the same entry count, and the pinned arm still holds
  less of the task instruction on every task. It shows that this way of
  pinning costs success. It does not show that the prompt's content is
  unimportant, and a pinning that leaves the instruction intact has not been
  run.
- D5 does not separate the extra entries from where they are spent. The
  unpinned arm holds about 337 more entries and also evicts nothing during
  the system turn, which the 50% arm compacts chunk by chunk.
- The new arms hold more entries than every 50% arm, ran from a later source
  at a later time and decoded more slowly.
- The 57 tasks belong to 19 families and the 38 new ones are further
  variants of the first 19. One device type, one model, the dev split, one
  retention level and a prompt of one length.
- Unresolved differences are not evidence of equality.
- This control is outside the main experiment matrix. One contributor
  authorized it and the team has not reviewed it.

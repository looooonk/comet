# Qwen3.5-9B on the RTX A6000: retries that differ, on 38 new tasks

The retry-curve and temperature-control studies finished, so the declared
analysis F1 to F6 can be reported. None of the six comparisons is supported.
The hypothesis formed on the 19 first tasks, that a compressed and rebuilt
configuration is a useful second kind of attempt beside the full cache, did
not hold on the 38 new tasks. Every number here is an oracle upper bound: it
assumes the passing attempt can be picked. Intervals in this summary are
family intervals.

- Best of two full-cache and two rebuilt attempts is 47.8% against 48.9% for
  four full-cache attempts, -1.1 points [-6.7, 4.7]. F1 expected a positive
  difference and is not supported.
- Within one 120-second budget, alternating full-cache and rebuilt attempts
  reaches 36.9% against 37.9% for full cache only, -1.0 points [-4.5, 2.5].
  F2 is not supported.
- Four rebuilt attempts reach 42.1% against 48.9% for four full-cache
  attempts, -6.8 points [-16.8, 3.2], unresolved. On the 19 first tasks the
  same statistic was +7.4.
- The hotter full-cache control neither helps nor separates from the mix:
  two full-cache and two hotter attempts reach 46.4%.

[Compact evidence](a6000-dev38-retry-mix.json) |
[Declared design](a6000-retry-mix-design.md) |
[Retry curve on the 19 first tasks](a6000-dev19-retry.md) |
[Eviction-schedule studies](a6000-dev57-schedule.md)

## Outcomes

The [retry-curve](../../../configs/qwen9b/a6000/dev38-retry-v1.json) and
[temperature-control](../../../configs/qwen9b/a6000/dev38-retry-hot-v1.json)
configurations ran unchanged on the 38 new dev tasks: 532 cells, each one
attempt from the task's initial state with its own 120-second budget. The
run manifests record sampling temperature 0.7 for the first study and 1.0
for the control, both with `top_p` 0.8.

| Arm | Seeds | Attempts | Passing | Tasks solved at least once | Tasks solved every time | Mean seconds per attempt |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Full cache | 37, 41, 43, 47, 53 | 190 | 58 (30.5%) | 20 | 6 | 41.7 |
| AgentKV 50%, dynamic rebuild | 37, 41, 43, 47, 53 | 190 | 45 (23.7%) | 17 | 2 | 49.8 |
| Full cache at temperature 1.0 | 59, 61, 67, 71 | 152 | 45 (29.6%) | 17 | 4 | 40.0 |

Best of k attempts on these seeds, averaged exactly over every choice of
distinct seeds:

| Arm | k = 1 | k = 2 | k = 3 | k = 4 |
| --- | ---: | ---: | ---: | ---: |
| Full cache | 30.5% | 39.2% | 44.7% | 48.9% |
| AgentKV 50%, dynamic rebuild | 23.7% | 33.7% | 39.0% | 42.1% |
| Full cache at temperature 1.0 | 29.6% | 39.0% | 42.8% | 44.7% |

The rebuilt arm is below the full cache at every k. On the 19 first tasks it
started below and crossed above by the second attempt.

## The six declared comparisons

Differences are in oracle success over the 38 tasks, in percentage points,
with the paired task bootstrap and the family interval (10,000 draws). Only
cells of the two studies enter, and every portfolio gives its attempts
distinct seeds. The Holm p-values adjust across the six. A comparison is
supported when both intervals exclude zero, and F1 and F2 only in the
expected positive direction. The analysis script was committed with the
design before any cell existed and ran unchanged; its hash is in the compact
evidence.

| | Comparison | Left | Right | Difference | Task interval | Family interval | Holm p | Outcome |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: | --- |
| F1 | Two full and two rebuilt, minus four full | 47.8% | 48.9% | -1.1 | [-8.2, 6.4] | [-6.7, 4.7] | 1.000 | Not supported: unresolved |
| F2 | Within 120 seconds: alternating, full first, minus full only | 36.9% | 37.9% | -1.0 | [-4.5, 2.9] | [-4.5, 2.5] | 1.000 | Not supported: unresolved |
| F3 | Two full and two rebuilt, minus two full and two hotter | 47.8% | 46.4% | +1.4 | [-3.7, 7.5] | [-3.9, 7.7] | 1.000 | Unresolved |
| F4 | Two full and two hotter, minus four full | 46.4% | 48.9% | -2.5 | [-7.6, 2.5] | [-6.1, 0.4] | 0.451 | Unresolved |
| F5 | Two full and two rebuilt, minus four rebuilt | 47.8% | 42.1% | +5.7 | [-1.7, 13.9] | [0.8, 11.5] | 0.132 | Unresolved |
| F6 | Four rebuilt, minus four full | 42.1% | 48.9% | -6.8 | [-20.5, 6.8] | [-16.8, 3.2] | 0.770 | Unresolved |

By the design's rules: F4 and F3 are both unresolved, so the hotter sampler
is not shown to add coverage and compression is not shown to add more than
it does. F6 and F5 are both unresolved, so neither the rebuilt arm's own
curve nor mixing is shown to gain. In F5 the family interval excludes zero
and the task interval does not, which the declared rule counts as
unresolved. Its sign is the one expected if full-cache attempts do better
on their own, which is the direction of F6.

The design recorded the same statistics on the 19 first tasks, where the
hypothesis was formed, as expected sizes:

| | 19 first tasks, in-sample | 38 new tasks |
| --- | ---: | ---: |
| F1 | +7.0 | -1.1 |
| F2 | +3.1 | -1.0 |
| F5 | -0.4 | +5.7 |
| F6 | +7.4 | -6.8 |

The signs of F1, F2 and F6 reversed. The in-sample advantage of the rebuilt
arm's retry curve did not carry to the new tasks.

## Descriptive, as declared

Within a shared budget on the new seeds, at most four attempts, each charged
its recorded seconds:

| Order | 120 seconds | 240 seconds |
| --- | ---: | ---: |
| Full cache only | 37.9% | 46.0% |
| Rebuilt only | 33.5% | 40.8% |
| Alternating, full cache first | 36.9% | 46.2% |
| Alternating, rebuilt first | 37.9% | 45.2% |

A budget above 120 seconds composes attempts that were each still capped at
120 seconds. One full-cache and one rebuilt attempt reach 38.7%.

With the first attempts of the earlier studies at seeds 17, 29 and 31 there
are eight attempts per task and arm. The first three seeds of the 38 tasks
were already reported, so these are descriptive only.

| | 38 new tasks | 19 first tasks | 57 tasks |
| --- | ---: | ---: | ---: |
| Full cache, one attempt | 30.6% | 27.6% | 29.6% |
| Full cache, best of four | 46.2% | 38.9% | 43.8% |
| Full cache, best of eight | 52.6% | 42.1% | 49.1% |
| Rebuilt, one attempt | 22.4% | 25.7% | 23.5% |
| Rebuilt, best of four | 43.2% | 45.7% | 44.1% |
| Rebuilt, best of eight | 52.6% | 52.6% | 52.6% |
| Two full and two rebuilt | 48.6% | 46.8% | 48.0% |
| Four full and four rebuilt | 57.3% | 51.8% | 55.4% |
| Tasks solved at least once, full | 20 | 8 | 28 |
| Tasks solved at least once, rebuilt | 20 | 10 | 30 |

The mix minus full cache only at the same number of attempts, with task and
family intervals:

| Attempts | 38 new tasks | 19 first tasks | 57 tasks |
| --- | --- | --- | --- |
| 2 | -0.2 [-4.9, 5.0] [-5.2, 5.5] | +4.6 [-2.6, 13.3] [-2.5, 13.3] | +1.4 [-2.7, 6.0] [-3.8, 7.7] |
| 4 | +2.4 [-4.1, 10.0] [-4.0, 10.0] | +7.9 [-2.0, 20.2] [-1.9, 20.2] | +4.2 [-1.3, 10.6] [-2.0, 12.3] |
| 8 | +4.6 [-4.1, 14.5] [-3.0, 13.2] | +9.7 [-0.7, 25.0] [-0.7, 25.0] | +6.3 [-0.7, 14.6] [0.3, 14.4] |

Within a shared budget with at most eight attempts, over the 57 tasks:

| Order | 120 seconds | 240 seconds | 480 seconds |
| --- | ---: | ---: | ---: |
| Full cache only | 36.7% | 43.3% | 48.2% |
| Rebuilt only | 34.6% | 46.1% | 51.1% |
| Alternating, full cache first | 38.2% | 48.2% | 54.8% |
| Alternating, rebuilt first | 38.3% | 47.8% | 54.6% |

With eight seeds the mix is ahead of full cache only by a few points at four
and eight attempts and at the larger budgets. The intervals include zero
except the family interval at eight attempts over 57 tasks, the 19 first
tasks carry most of the difference, and none of this was a declared
comparison. At the 120-second budget, full cache only and the two
alternating orders are within two points of each other, and rebuilt only is
lowest.

## How attempts go

Counts are single attempts on the new seeds.

| Arm | Attempts | Opens with the listing | Rejected login | Wrong arguments | Completed | Completed and failed | Context limit | Timed out | Protocol failure limit | Attempts rebuilt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache | 190 | 190 | 8 | 32 | 162 | 104 | 11 | 13 | 4 | 0 |
| AgentKV 50%, dynamic rebuild | 190 | 85 | 31 | 67 | 104 | 59 | 63 | 12 | 11 | 166 |
| Full cache at temperature 1.0 | 152 | 151 | 4 | 23 | 136 | 91 | 10 | 6 | 0 | 0 |

The rebuilt arm reaches the context limit in 63 of 190 attempts against 11
for the full cache, and opens with the API listing in 85. In all three arms
most completed attempts fail, 104 of 162 for the full cache, so a gain in
oracle coverage would not by itself be a gain in delivered success.

## Cost

From the shared analyses.

| Arm | Seconds per rebuild | Mean peak KV | Largest peak total VRAM | Decode tokens per second | Attempt-seconds per passing attempt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full cache | | 305 MiB | 23.06 GiB | 23.9 | 137 |
| AgentKV 50%, dynamic rebuild | 4.0 | 243 MiB | 23.06 GiB | 24.2 | 210 |
| Full cache at temperature 1.0 | | 308 MiB | 23.06 GiB | 25.1 | 135 |

All 166 requested rebuilds were admitted and completed, and no cell was
infeasible. A rebuilt attempt takes 49.8 seconds on average against 41.7 for
a full-cache attempt, so equal attempt counts are not equal budgets; F2 is
the budget-matched comparison.

## Execution

Both studies ran from source `9033d07`, the pin of the
[eviction-schedule studies](a6000-dev57-schedule.md), whose setup,
qualification and smoke run passed on November 26, 2026. That smoke run
includes an unchanged arm that reproduced the reference study's token stream
on one of its two cells and diverged on the other at a tool observation that
listed the same values in another order.

The temperature control ran one condition group from 20:37 to 22:25 EST on
November 26 and the retry curve two groups from 00:25 to 03:15 on November
27, on node-local storage with one launch each, scored offline. Neither
guard tripped. The largest ten-cell medians the guards logged were 0.63
seconds of reset, 0.71 of tool time and 0.07 of trajectory save in the retry
curve, and 0.58, 1.65 and 0.07 in the control. Of the 532 attempts, 402
completed, 84 reached the context limit, 31 timed out and 15 ended at the
protocol's failure limit. The largest budget overshoot of a cell is 0.46
seconds.

Two attempts spent 68.1 and 103.7 seconds in tool calls, one of the rebuilt
arm and one of the hotter arm. Both timed out and count as failures. The
compact evidence holds the hashes, digests, comparisons and per-arm
measurements.

## Limits

- Portfolios are composed offline from independent attempts. No cell varies
  its configuration between attempts.
- Oracle success needs a selector to be realized. Most completed attempts
  fail in every arm, so coverage is not delivered success.
- An unresolved comparison is not evidence of equality. These studies do not
  show that mixing cannot help; they show no gain at four attempts or at 120
  seconds on tasks that did not produce the hypothesis.
- One compressed configuration, the streamed 50% arm with the dynamic
  rebuild, stood for "compressed". The eviction-schedule arms, which solve
  more, were declared at the same time and were not part of a portfolio.
- One temperature is one design among many. An unresolved F4 does not show
  that no sampling change helps.
- The 38 tasks are variants of the 19 task families. One model, one
  benchmark, one device type, the dev split.
- These studies are outside the main experiment matrix. One contributor
  authorized them and the team has not reviewed them.

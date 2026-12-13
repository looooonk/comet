# Qwen3.5-9B on the RTX A6000: rebuild once or retry twice, on 57 dev tasks

The retry-arms study finished on the rented host, so the declared analysis
R1 to R4 can be reported. None of the four comparisons is supported. At
equal occupied KV, a rebuilt attempt is ahead of twice as many never-rebuild
attempts in all four, by 1 to 5 points, and every interval includes zero.
Every number here is an oracle upper bound: it assumes the passing attempt
can be picked. Intervals in this summary are family intervals.

- One fixed-rebuild attempt reaches 23.1% against 21.0% for the best of two
  never-rebuild attempts, +2.1 points [-4.0, 8.6]. Two against four: 34.3%
  against 29.4%, +4.9 [-3.4, 13.8].
- One dynamic-rebuild attempt reaches 21.9% against 21.0%, +0.9
  [-4.7, 6.8]. Two against four: 33.0% against 29.4%, +3.7 [-4.8, 12.7].
- On the 38 new tasks alone the four differences are +1.1, +3.4, -1.1 and
  +0.8. On the 19 first tasks, where the comparison was first made, they
  were +4.1, +7.9, +4.8 and +9.4.
- The rented host is slower than the cluster nodes: it decodes 5% more
  slowly for the full cache and 12% more slowly for the dynamic arm, the one
  compressed arm that ran on both. The declared comparisons are among
  compressed arms on one machine type per task, so they do not mix the two
  speeds.

[Compact evidence](a6000-dev38-retry-arms.json) |
[Declared design](a6000-dev38-retry-arms-design.md) |
[Qualification of the rented host](validation/a6000-rented-cap24.json) |
[Retry curve on the 19 first tasks](a6000-dev19-retry.md) |
[Retry portfolios on the 38 tasks](a6000-dev38-retry-mix.md)

## Outcomes

The [configuration](../../../configs/qwen9b/a6000/dev38-retry-rented-v1.json)
ran unchanged on one rented RTX A6000 host: 760 cells, each one attempt from
the task's initial state with its own 120-second budget, at seeds 37, 41,
43, 47 and 53.

| Arm on the 38 tasks, rented host | Attempts | Passing | Tasks solved at least once | Tasks solved every time | Attempts rebuilt | Mean seconds per attempt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache | 190 | 61 (32.1%) | 21 | 7 | 0 | 43.6 |
| AgentKV 50%, never rebuild | 190 | 24 (12.6%) | 13 | 0 | 0 | 60.4 |
| AgentKV 50%, fixed rebuild | 190 | 42 (22.1%) | 19 | 0 | 168 | 61.8 |
| AgentKV 50%, dynamic rebuild | 190 | 38 (20.0%) | 17 | 0 | 171 | 59.1 |

The design recorded the first attempts of the same tasks at seeds 17, 29 and
31 on the cluster nodes: 30.7% for full cache, 10.5% for never rebuild,
21.1% for the fixed rebuild and 20.2% for the dynamic rebuild. The rented
host's rates at the five new seeds are within about two points of each.

The 19 first tasks keep their eight cluster attempts per arm from the
[retry curve](a6000-dev19-retry.md): 42, 23, 38 and 39 passing of 152.

Best of k attempts, averaged exactly over every choice of distinct seeds:

| Arm | Tasks | k = 1 | k = 2 | k = 3 | k = 4 | k = 5 | k = 8 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache | 38, rented | 32.1% | 41.6% | 47.9% | 52.1% | 55.3% | |
| AgentKV 50%, never rebuild | 38, rented | 12.6% | 21.1% | 26.6% | 30.5% | 34.2% | |
| AgentKV 50%, fixed rebuild | 38, rented | 22.1% | 33.9% | 40.8% | 45.8% | 50.0% | |
| AgentKV 50%, dynamic rebuild | 38, rented | 20.0% | 31.3% | 37.9% | 42.1% | 44.7% | |
| Full cache | 19, cluster | 27.6% | 33.8% | 37.1% | 38.9% | 40.0% | 42.1% |
| AgentKV 50%, never rebuild | 19, cluster | 15.1% | 20.9% | 24.5% | 27.1% | 28.9% | 31.6% |
| AgentKV 50%, fixed rebuild | 19, cluster | 25.0% | 35.0% | 40.1% | 43.0% | 44.7% | 47.4% |
| AgentKV 50%, dynamic rebuild | 19, cluster | 25.7% | 36.5% | 42.3% | 45.7% | 48.0% | 52.6% |

At equal attempt counts both rebuilt arms are above never rebuild at every
k on both task sets. On the 38 tasks the full cache is above all three at
every k; on the 19 first tasks the rebuilt arms cross above it from the
second attempt.

## The four declared comparisons

Differences are in oracle success over the 57 dev tasks, in percentage
points, paired by task, with the paired task bootstrap and the family
interval (10,000 draws). Two never-rebuild attempts are counted as one
rebuilt attempt at equal occupied KV, which is generous to retrying. Each
task uses attempts of one machine type only. A comparison is supported when
both intervals exclude zero in the expected positive direction and the
Holm-adjusted family p-value across the four is below 0.05. The analysis
script was committed before any score of the study was read and ran
unchanged; its hash is in the compact evidence.

| | Comparison | Left | Right | Difference | Task interval | Family interval | Family p | Holm p | Outcome |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| R1 | One fixed rebuild minus best of two never rebuild | 23.1% | 21.0% | +2.1 | [-3.4, 7.8] | [-4.0, 8.6] | 0.523 | 1.000 | Not supported: unresolved |
| R2 | Best of two fixed rebuild minus best of four never rebuild | 34.3% | 29.4% | +4.9 | [-2.4, 12.7] | [-3.4, 13.8] | 0.258 | 1.000 | Not supported: unresolved |
| R3 | One dynamic rebuild minus best of two never rebuild | 21.9% | 21.0% | +0.9 | [-3.9, 5.8] | [-4.7, 6.8] | 0.762 | 1.000 | Not supported: unresolved |
| R4 | Best of two dynamic rebuild minus best of four never rebuild | 33.0% | 29.4% | +3.7 | [-3.2, 10.7] | [-4.8, 12.7] | 0.413 | 1.000 | Not supported: unresolved |

All four differences have the expected sign and none is resolved. In each,
about as many tasks gain as lose: 14 against 12 in R1 and R2, 13 against 12
in R3 and 13 against 13 in R4.

The design expected interval half-widths of roughly 4 to 8 points on 57
tasks, a difference near +8 to sit close to the boundary and a difference
near +4 to stay unresolved. The family half-widths are 6 to 9 points and the
differences are a fifth to three fifths of those on the 19 first tasks, so
all four stay unresolved. An unresolved comparison is not evidence that
rebuilding once and retrying twice are equal.

## Descriptive, as declared

### The two task sets

Task and family intervals follow each difference.

| | 19 first tasks, cluster | 38 new tasks, rented | 57 tasks |
| --- | --- | --- | ---: |
| R1 | +4.1 [-5.2, 14.5] [-5.5, 14.6] | +1.1 [-5.3, 8.2] [-6.8, 10.0] | +2.1 |
| R2 | +7.9 [-3.9, 22.2] [-4.3, 22.0] | +3.4 [-5.3, 12.6] [-6.1, 13.7] | +4.9 |
| R3 | +4.8 [-2.1, 13.0] [-2.3, 12.9] | -1.1 [-7.4, 5.0] [-7.6, 5.8] | +0.9 |
| R4 | +9.4 [-0.8, 22.0] [-0.9, 21.8] | +0.8 [-8.2, 9.2] [-8.2, 9.7] | +3.7 |

The 19 first tasks carry most of each difference. The differences there are
those of the retry curve; the interval ends differ from that record's by up
to 0.4 points because this analysis draws with its own bootstrap seed. On the
38 new tasks the dynamic rebuild is level with retrying and the fixed
rebuild is slightly ahead. The two task sets ran on different machines, so
the smaller differences on the 38 tasks cannot be assigned to the tasks or
to the host.

### The rented host against the cluster nodes

The full-cache and dynamic arms ran at the same five seeds on the same 38
tasks on cluster nodes in the [retry-mix study](a6000-dev38-retry-mix.md).

| Arm | Passing of 190, rented | Passing of 190, cluster | Rented minus cluster | Task interval | Family interval | Cells whose outcome differs | Mean seconds per attempt, rented and cluster | Median decode tokens per second, rented and cluster |
| --- | ---: | ---: | ---: | --- | --- | ---: | --- | --- |
| Full cache | 61 | 58 | +1.6 | [-3.2, 6.3] | [-3.2, 7.4] | 27 | 43.6, 41.7 | 22.8, 24.1 |
| AgentKV 50%, dynamic rebuild | 38 | 45 | -3.7 | [-11.1, 3.2] | [-8.9, 1.6] | 37 | 59.1, 49.8 | 21.6, 24.5 |

Neither difference in success is resolved. The same seed does not give the
same outcome on the two hosts in 27 and 37 of 190 cells.

The rented host is slower. It decodes 5% more slowly for the full cache and
12% more slowly for the dynamic arm, whose attempts take 9.3 seconds longer
than on the cluster nodes. On the cluster nodes the dynamic arm decoded as
fast as the full cache; on the rented host all three compressed arms decode
at 21.6 tokens per second against 22.8 for the full cache. The never-rebuild
and fixed-rebuild arms have no cluster attempts on these tasks at these
seeds. The cause was not investigated. Mean charged seconds per attempt at
the same seeds:

| | Full cache, rented | Full cache, cluster | Dynamic, rented | Dynamic, cluster |
| --- | ---: | ---: | ---: | ---: |
| Inference | 41.5 | 40.3 | 53.0 | 44.9 |
| of which compaction | 0 | 0 | 3.0 | 2.5 |
| Rebuild, per rebuilt attempt | | | 4.6 | 4.0 |
| Environment reset | 0.77 | 0.63 | 0.75 | 0.58 |
| Tool calls | 0.82 | 0.69 | 0.55 | 0.69 |
| Trajectory save | 0.37 | 0.05 | 0.43 | 0.04 |

The dynamic arm reaches the context limit in 72 attempts on the rented host
against 63 on the cluster nodes and completes 89 against 104.

R1 to R4 compare compressed arms that ran on one machine type per task, at
one decode speed. The comparisons with the full cache below include the 38
rented tasks, where the compressed arms decode more slowly than the full
cache under the same 120 seconds.

### Four rebuilt against eight never-rebuild attempts

This tier needs eight attempts per arm. On the 38 tasks that mixes three
cluster attempts with five rented ones in every arm.

| Tasks | Comparison | Left | Right | Difference | Task interval | Family interval |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 19, cluster | Four fixed minus eight never | 43.0% | 31.6% | +11.4 | [-1.3, 28.2] | [-1.5, 28.1] |
| 19, cluster | Four dynamic minus eight never | 45.7% | 31.6% | +14.1 | [-0.5, 32.2] | [-0.6, 32.0] |
| 57, hosts mixed on 38 | Four fixed minus eight never | 43.6% | 35.1% | +8.5 | [0.1, 17.6] | [-1.9, 20.8] |
| 57, hosts mixed on 38 | Four dynamic minus eight never | 42.6% | 35.1% | +7.5 | [-0.5, 16.0] | [-3.8, 19.7] |

The differences grow with the tier, as in R1 against R2 and R3 against R4.
The family intervals include zero and this tier was not a declared
comparison.

### Against the full cache at equal occupied KV

Over the 57 tasks, with one full-cache attempt counted as two never-rebuild
attempts or one rebuilt attempt.

| Tier | Comparison | Left | Right | Difference | Task interval | Family interval |
| --- | --- | ---: | ---: | ---: | --- | --- |
| One full attempt | Two never minus one full | 21.0% | 30.6% | -9.6 | [-18.3, -1.5] | [-21.1, 1.1] |
| One full attempt | One fixed minus one full | 23.1% | 30.6% | -7.5 | [-16.4, 0.9] | [-19.0, 4.2] |
| One full attempt | One dynamic minus one full | 21.9% | 30.6% | -8.7 | [-17.5, -0.1] | [-21.6, 3.9] |
| Two full attempts | Four never minus two full | 29.4% | 39.0% | -9.6 | [-20.5, 0.8] | [-24.3, 5.1] |
| Two full attempts | Two fixed minus two full | 34.3% | 39.0% | -4.7 | [-14.2, 4.6] | [-17.1, 8.9] |
| Two full attempts | Two dynamic minus two full | 33.0% | 39.0% | -6.0 | [-15.6, 3.8] | [-20.5, 9.0] |

Every compressed option is below the full cache by 5 to 10 points. Every
family interval includes zero; the task interval excludes it for two never
against one full and for one dynamic against one full.

### Without an oracle

The self-report selector takes attempts in seed order and keeps the first
that completes and reports success, else the last one. It is one ordering
per task, without intervals.

| Arm | Tasks | k = 1 | k = 2 | k = 4 | k = 5 | k = 8 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Full cache | 38, rented | 31.6% | 31.6% | 34.2% | 34.2% | |
| AgentKV 50%, never rebuild | 38, rented | 7.9% | 15.8% | 23.7% | 23.7% | |
| AgentKV 50%, fixed rebuild | 38, rented | 15.8% | 28.9% | 39.5% | 42.1% | |
| AgentKV 50%, dynamic rebuild | 38, rented | 13.2% | 23.7% | 31.6% | 31.6% | |
| Full cache | 19, cluster | 26.3% | 26.3% | 31.6% | 31.6% | 31.6% |
| AgentKV 50%, never rebuild | 19, cluster | 5.3% | 21.1% | 21.1% | 21.1% | 26.3% |
| AgentKV 50%, fixed rebuild | 19, cluster | 15.8% | 26.3% | 31.6% | 31.6% | 36.8% |
| AgentKV 50%, dynamic rebuild | 19, cluster | 31.6% | 36.8% | 42.1% | 42.1% | 42.1% |

### Cost

On the rented host, 38 tasks.

| Arm | Mean seconds per attempt | Attempt-seconds per passing attempt | Seconds per rebuild | Mean peak KV | Largest peak total VRAM | Median decode tokens per second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full cache | 43.6 | 136 | | 299 MiB | 23.06 GiB | 22.8 |
| AgentKV 50%, never rebuild | 60.4 | 478 | | 194 MiB | 23.06 GiB | 21.6 |
| AgentKV 50%, fixed rebuild | 61.8 | 279 | 4.6 | 251 MiB | 23.06 GiB | 21.6 |
| AgentKV 50%, dynamic rebuild | 59.1 | 295 | 4.6 | 251 MiB | 23.06 GiB | 21.6 |

On the 19 cluster tasks the attempt-seconds per passing attempt are 137,
387, 208 and 198 in the same order.

Equal occupied KV is not equal time. Two never-rebuild attempts take 120.8
seconds on average on the rented host against 61.8 and 59.1 for one rebuilt
attempt, so R1 to R4 give retrying about twice the time of rebuilding. Every
triggered rebuild was admitted and completed: 168 in the fixed arm and 171
in the dynamic arm, at most one per attempt, the largest taking 10.8 and
13.0 seconds.

## Execution

The study ran from source `9033d07`, the pin of the retry-mix study, with no
local change, as one run with one launch. The run manifest records sampling
temperature 0.7 with `top_p` 0.8, the 24 GiB cap and the declared
configuration digest. Scoring ran offline after all attempts.

The rented host is a container on a shared machine with one RTX A6000,
driver 595.91.07, and an AMD EPYC 7452. It passed the cohort's qualification
on December 8, 2026 before any study cell: 89 live checks, the refusal of a
rebuild that would exceed the cap, capacity at the 16,384-token limit with a
peak of 23.05 GiB, the interruption check and the smoke run, whose one task
was unsolved under all four conditions. A first start of the qualification
was stopped during its live checks to add a wait to the chain script;
nothing of it is used.

The run launched at 11:36 EST on December 8 and executed arm by arm; its
last cell finished at 23:30 EST. The run process exited 26 minutes after the
last cell, which the study log does not
explain and which is outside every budget. Scoring finished at 00:18 EST on
December 9. The rental was about 13.2 hours and about $7 at the provider's
reported rate.

The design's checks on the run:

- **Cells.** 760 of 760 present and scored, one attempt each, none
  interrupted or in flight.
- **Statuses.** 429 attempts completed, 222 reached the context limit, 66
  timed out and 43 ended in an error: 42 at the protocol's failure limit and
  one when the budget expired while the outcome was being saved. All count
  as failures. Of the 66 timeouts, 64 expired during inference, one during
  the trajectory save and one with the shared budget already spent.
- **Memory.** The largest peak total VRAM of any attempt is 23.06 GiB, under
  the 24 GiB cap in all 760.
- **Budget.** The largest overshoot of a cell is 0.19 seconds.
- **Charged times.** Per arm, the mean reset is 0.75 to 0.78 seconds, the
  mean tool time 0.50 to 0.82 and the mean trajectory save 0.35 to 0.43. The
  largest values are 2.96, 13.77 and 3.83 seconds. The cohort's records give
  0.61, 0.69 and 0.05 for the means. The cohort's guard jobs belong to the
  cluster and did not run here.

The compact evidence holds the hashes, digests, comparisons and per-arm
measurements.

## Limits

- One rented host for the 38 tasks, slower than the cluster nodes, by more
  for the dynamic arm than for the full cache. No declared comparison pools
  the two machine types within a task, but the two task sets differ in
  machine as well as in tasks.
- An unresolved comparison is not evidence of equality. The study does not
  show that rebuilding once and retrying twice are the same; it shows no
  resolved difference on 57 tasks.
- Oracle success needs a selector to be realized. Most completed attempts
  fail in every arm, 111 of 172 for the full cache on the rented host.
- Attempts are independent, each with its own 120 seconds. Nothing here
  measures attempts that share one budget, and equal occupied KV gives
  retrying about twice the time.
- Counting two attempts at 50% retention as one full-cache attempt is
  generous to retrying: the mean peak KV of a never-rebuild attempt is 194
  MiB against 299 MiB for the full cache.
- Five attempts per arm on the 38 tasks, eight on the 19. The 38 tasks are
  variants of the 19 task families.
- One model, one benchmark, one retention level, one device type, the dev
  split.
- This study is outside the main experiment matrix. One contributor
  authorized it and the team has not reviewed it.

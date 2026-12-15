# L4 recovery results on 50 held-out AppWorld tasks

[Team counts by seed](team-grid.csv) · [Group 2 runs](#group-2-results) · [Cell outcomes](cells.csv) · [Presentation figures](../figures/presentation/)

At 50% KV retention, AgentKV solved **16 of 150** task–seed pairs without
recovery, **29** with fixed recovery and **31** with dynamic recovery.
All 31 dynamic successes came on the first attempt. At 75% retention, fixed
recovery led with 42 successes, compared with 38 without recovery and 32
with dynamic recovery.

![Line plots of oracle and first-attempt successes by KV retention for all three methods](../figures/l4-recovery-lines.png)

## Reading the grid

Each point covers the same 50 tasks with seeds 17, 29 and 31. The four team
groups measured 36 conditions in total, for 5,400 scored cells. Each cell
allowed up to two sequential attempts sharing 120 seconds. Oracle success
counts either attempt succeeding and assumes perfect selection. First-attempt
success counts only the initial try.

Qwen3.5-9B ran on a single NVIDIA L4 per worker with a 21 GiB total VRAM cap.
Fixed recovery requested a cache rebuild after at least four tool calls.
Dynamic recovery required both 6,144 context tokens and three tool calls.
Each attempt allowed at most one rebuild.

![Success counts out of 150 by method, retention and recovery policy](../figures/l4-recovery-grids.png)

The [team CSV](team-grid.csv) gives all 36 points with their per-seed counts.
The plots use the original L4 recovery runs from
[group 1](https://github.com/looooonk/comet/blob/f468ddef2c15ba7d3d68e433814ec82d0358926e/documents/records/qwen9b/l4-fleet-g1-final-results-2026-12-09.json),
[group 2](conditions.csv),
[group 3](https://github.com/looooonk/comet/blob/78ee2871894868980b374b80f8b1f85638065b25/documents/records/qwen9b/l4-fleet-g3-status-2026-12-08.json)
and [group 4](https://github.com/looooonk/comet/blob/019da0a50d039924d96d8816e1e59808a8bb3c2e/documents/records/qwen9b/l4-g4-test50/README.md).
Hosts and interruption rates varied across runs. The plots describe observed
outcomes under those conditions. The separate two-call trigger experiments
and other GPU cohorts are excluded.

## Group 2 results

Each entry shows **first-attempt / oracle successes** out of 50 tasks.

| Policy | Seed | StreamingLLM 25% | R-KV 90% | R-KV 75% |
|---|---:|---:|---:|---:|
| Never | 17 | 0 / 0 | 10 / 11 | 9 / 9 |
| Never | 29 | 0 / 0 | 9 / 9 | 10 / 10 |
| Never | 31 | 0 / 0 | 9 / 9 | 13 / 13 |
| Fixed | 17 | 0 / 0 | 12 / 13 | 9 / 9 |
| Fixed | 29 | 0 / 0 | 12 / 13 | 9 / 10 |
| Fixed | 31 | 0 / 0 | 9 / 9 | 9 / 9 |
| Dynamic | 17 | 0 / 0 | 8 / 10 | 10 / 11 |
| Dynamic | 29 | 0 / 0 | 8 / 11 | 11 / 12 |
| Dynamic | 31 | 0 / 0 | 9 / 9 | 10 / 10 |

At 90% retention, fixed recovery raised R-KV oracle success from 29/150 to
35/150, a difference of 4.0 percentage points (paired 95% interval −1.3 to
+9.3). At 75%, it fell from 32/150 to 28/150. All R-KV policy intervals
include zero. StreamingLLM at 25% had no successes under any policy, so its
bootstrap differences are identically zero on this sample.

The nine runs covered 1,350 cells. Of 1,830 attempts, 562 completed normally,
1,181 timed out, 75 ended in errors, 11 reached the context limit and one
was interrupted. All stayed in the comparison. The interrupted attempt
on task `c77c005_2` used its full 120 seconds. The [launch](../l4-fleet-g2-launch-2026-12-10.md)
and [continuation](../l4-fleet-g2-continuation-2026-12-11.md) records describe
qualification, the stalled tool call and how the remaining work resumed.

## Group 2 evidence

| File | Contents |
|---|---|
| [Cell outcomes](cells.csv) | All 1,350 task, seed and condition combinations with scores, attempt statuses and elapsed seconds |
| [Condition summaries](conditions.csv) | All 27 condition and seed combinations with latency, throughput, estimated FLOPs, memory and recovery costs |
| [Paired comparisons](paired-differences.csv) | Oracle success differences in percentage points, computed as policy minus reference |
| [Artifact inventory](artifacts.csv) | Run IDs, configuration and execution digests, and SHA-256 hashes of the frozen files, manifests, scores, analyses and archives |

The comparisons resample 50 sorted task IDs with replacement, keeping all
seeds and policies together within each task. The intervals use the 250th
and 9,750th sorted differences from 10,000 draws with Python
`random.Random(42).choices`. They measure task variation and have no
multiple-comparison adjustment.

Resource summaries use the archived analyzer values. Interrupted or timed-out
attempts can have partial measurements. The FLOP totals include lower bounds
and the CSV lists how many attempts have complete estimates. Blank recovery
times indicate no recorded requests. Match each unit to its
[frozen configuration](../../../../configs/qwen9b/l4/) by replacing
`UNIT` in `test50-recovery-mirror-v1-UNIT.json` with the unit ID.

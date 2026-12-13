# AgentKV recovery on NVIDIA L4

**Rebuilding the KV cache helped most at 50% retention.** Across three matched seeds, success rose from 16/150 with recovery disabled to 29/150 with fixed recovery and 31/150 with dynamic recovery. The two extra successes for dynamic recovery amount to 1.3 percentage points over fixed recovery, with a paired 95% interval of −3.3 to +6.0 points. These runs support enabling recovery at 50% retention, but leave the choice of trigger open.

## Results by retention

Each entry counts successful task–seed pairs out of 150. The same 50 held-out AppWorld tasks appear under each seed. Oracle success counts a task if either of up to two sequential attempts succeeded within their shared 120-second budget. It assumes perfect selection. First-attempt success shows what was already solved on the initial try.

| KV retained | Oracle, never | Oracle, fixed | Oracle, dynamic | First attempt, never | First attempt, fixed | First attempt, dynamic |
|---|---:|---:|---:|---:|---:|---:|
| 75% | 38 | 42 | 32 | 33 | 36 | 27 |
| 50% | 16 | 29 | 31 | 16 | 27 | 31 |
| 25% | 0 | 2 | 2 | 0 | 2 | 2 |

- **75% retention.** Fixed recovery led dynamic recovery by 10 successes. Its four-success advantage over disabled recovery was less certain (+2.7 percentage points, paired 95% interval −4.7 to +10.0).
- **50% retention.** Fixed and dynamic recovery both improved on disabled recovery in each seed. All 31 dynamic successes occurred on the first attempt. The observed gain therefore does not require a second attempt to explain it.
- **25% retention.** Each recovery policy solved only 2/150 task–seed pairs, both in seed 17. Under this budget, recovery offered little practical benefit at the most aggressive compression level tested.

## All nine scored batches

Each success column is out of 50. Interruptions count attempts across all three retention levels within a batch. They remained in scoring. The unequal interruption counts limit how precisely these differences can be attributed to the recovery policy.

| Recovery | Seed | 75% | 50% | 25% | Interrupted attempts |
|---|---:|---:|---:|---:|---:|
| Never | 17 | 11 | 6 | 0 | 14 |
| Never | 29 | 13 | 4 | 0 | 10 |
| Never | 31 | 14 | 6 | 0 | 13 |
| Fixed | 17 | 11 | 10 | 2 | 8 |
| Fixed | 29 | 15 | 11 | 0 | 6 |
| Fixed | 31 | 16 | 8 | 0 | 11 |
| Dynamic | 17 | 10 | 10 | 2 | 0 |
| Dynamic | 29 | 11 | 9 | 0 | 0 |
| Dynamic | 31 | 11 | 12 | 0 | 1 |

## Experiment and evidence

The sweep finished on December 12, 2026. Qwen3.5-9B ran on one NVIDIA L4 with a 21 GiB peak total VRAM cap. Each policy used the same AgentKV retention grid, tasks and seeds. Fixed recovery requested a rebuild after at least four tool calls. Dynamic recovery required both at least 6,144 context tokens and at least three tool calls. An admitted rebuild re-prefilled the transcript and reapplied retention, at most once per attempt. The experiment measured the effect of recovery under a fixed inference budget. It did not independently vary how saved memory was spent.

The paired intervals resample 50 task IDs with replacement, keeping all three seeds and policies together within each sampled task. The reported endpoints are the 250th and 9,750th sorted differences from 10,000 draws (Python random seed 42, task IDs sorted). Intervals describe task variation in this cohort and are unadjusted for multiple comparisons.

| Evidence | Contents |
|---|---|
| [Cell outcomes](cells.csv) | All 1,350 scored task/seed/condition combinations, including first-attempt and oracle success |
| [Condition summaries](conditions.csv) | All 27 groups, with attempt counts, latency, throughput, estimated FLOPs, measured memory and recovery costs |
| [Paired differences](paired-differences.csv) | Oracle differences in percentage points and paired task-bootstrap intervals |
| [Artifact inventory](artifacts.csv) | Nine run IDs, execution and configuration digests, and SHA-256 hashes of the frozen inputs, score files, analyses and raw run archives |

The execution revision was `078b65ac1780a46b2446e072a56f30d5888ece09`. The [G4 launcher](../../../../infra/gcp/run_agentkv_g4.sh) selects the nine [prepared configurations](../../../../configs/qwen9b/l4/prepared/). Memory and compute columns in the condition summaries are the recorded analyzer estimates or measurements over available observations. The archived analyses include per-metric coverage.

## Follow-up analysis

The [failure breakdown and timing diagnostic](failures/README.md) trace the first
failed tool call, compare trigger coverage and show how much time recovery used.

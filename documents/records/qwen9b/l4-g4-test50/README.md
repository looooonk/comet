# AgentKV recovery on NVIDIA L4

**Rebuilding the KV cache helped most at 50% retention.** Across three matched seeds, oracle success rose from 10.7% without recovery to 19.3% with Fixed@4 and 20.7% with Dynamic. Dynamic led Fixed@4 by 1.3 percentage points, with a paired 95% interval of −3.3 to +6.0 points. These runs support enabling recovery at 50% retention, but leave the choice of trigger open.

## Results by retention

Each rate covers 150 task–seed pairs. The same 50 held-out AppWorld tasks appear under each seed. Oracle success counts a pair if either of up to two sequential attempts succeeded within their shared 120-second budget. It assumes perfect selection. First-attempt success shows what was already solved on the initial try.

| KV retained | First, Never | Oracle, Never | First, Fixed@4 | Oracle, Fixed@4 | First, Dynamic | Oracle, Dynamic |
|---|---:|---:|---:|---:|---:|---:|
| 75% | 22.0% | 25.3% | 24.0% | 28.0% | 18.0% | 21.3% |
| 50% | 10.7% | 10.7% | 18.0% | 19.3% | 20.7% | 20.7% |
| 25% | 0.0% | 0.0% | 1.3% | 1.3% | 1.3% | 1.3% |

- **75% retention.** Fixed@4 led Dynamic by 6.7 percentage points in oracle success. Its advantage over Never was less certain (+2.7 points, paired 95% interval −4.7 to +10.0).
- **50% retention.** Fixed@4 and Dynamic both improved on Never in each seed. Every Dynamic success occurred on the first attempt. The observed gain therefore does not require a second attempt to explain it.
- **25% retention.** Both recovery policies reached only 1.3% oracle success, all at seed 17. Under this budget, recovery offered little practical benefit at the most aggressive compression level tested.

## All nine scored batches

Each retention column counts oracle successes out of 50 tasks per seed. Interruptions count attempts across all three retention levels within a batch. They remained in scoring. The unequal interruption counts limit how precisely these differences can be attributed to the recovery policy.

| Recovery | Seed | 75% | 50% | 25% | Interrupted attempts |
|---|---:|---:|---:|---:|---:|
| Never | 17 | 11 | 6 | 0 | 14 |
| Never | 29 | 13 | 4 | 0 | 10 |
| Never | 31 | 14 | 6 | 0 | 13 |
| Fixed@4 | 17 | 11 | 10 | 2 | 8 |
| Fixed@4 | 29 | 15 | 11 | 0 | 6 |
| Fixed@4 | 31 | 16 | 8 | 0 | 11 |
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

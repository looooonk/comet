# Investigations and followup studies

[Ledger index](README.md) | [Reproducibility](reproducibility.md)

The [corrective replication](../documents/records/qwen9b/test50-cuda-repair.md)
and all three [development follow-ups](#dev-recovery-followups) completed.
The unsuccessful launches below remain separate from the scored runs.

## AgentKV CUDA investigation and corrective replication

![Original AgentKV 90% failures in execution order](../documents/records/qwen9b/figures/agentkv90-failure-timeline.png)

The original AgentKV 90% condition scores 2/50 oracle successes and has 100
attempts: ten normal completions, 31 allocator OOMs and 59 CUDA illegal accesses.
The first illegal access occurs in the second attempt on the 21st task,
`fd1f8fa_3`; the next 58 attempts on 29 tasks fail almost immediately. This is
one initial fault and a poisoned-process cascade, not 59 independent accuracy
failures. The originating kernel remains unidentified.

The audit also confirms retained exception tracebacks holding failed-operation
tensors. Repairs stop after fatal CUDA faults, preserve charged failure journals,
release exception frames and retain traceback text. Fresh-process synthetic and
saved-history replays succeed without CUDA errors or OOMs, but do not reproduce
the original long-lived process or prove the cause of each historical OOM.

| Corrective study field | Declared value |
| --- | --- |
| Config | [`test50-cuda-repair-v2.json`](../configs/qwen9b/blackwell/test50-cuda-repair-v2.json), [five partitions](../configs/qwen9b/blackwell/test50-cuda-repair-v2-parts/index.json) |
| Coverage | Same 50 previously inspected test tasks; 5 conditions; 250 scored cells |
| Conditions | AgentKV 90/80%, R-KV 90/80%, full-cache N=2; never rebuild |
| Matched settings | Qwen3.5-9B hybrid BF16, seed 17, v4 prompt, 16K context, 120 s shared by N≤2, Blackwell at 24 GiB |
| Changed execution | Repaired source `d97c49d`; separate process/GPU per condition; job-local owned checkout, runtime and generated AppWorld code cache |
| Gate | Matching [two-task dev check](../configs/qwen9b/blackwell/cuda-repair-dev-v1.json) for each worker; gate and final execution use separate processes |
| Completed November 11 | [Scored counts](../documents/records/qwen9b/test50-cuda-repair.csv) and [timing audit](../documents/records/qwen9b/test50-cuda-repair-summary.json) |
| Evidence | [Audit and launch JSON](../documents/records/qwen9b/agentkv90-investigation.json), [investigation report](../documents/records/qwen9b/agentkv90-investigation.md) |

In the corrective cohort AgentKV solved 10/50 tasks at 90% retention and
9/50 at 80%. The paired difference was +2 percentage points [−10, +14].
All 383 attempts ran without CUDA errors or OOMs. These tasks had already
been inspected, and process lifetime, cache placement and storage conditions
changed. Keep the original 2/50 result and failures in the original cohort.

## Dev recovery followups

All three studies retain the original 19 dev tasks and Blackwell 24 GiB,
120-second, 16K, hybrid BF16 regime unless noted. Their declarations preserve
the source/runtime of the seed-17 study (`6164ba9`), with new configuration
versions staged separately. The links below distinguish completed runs from earlier voided launches.

| Study | Change and purpose | Scored coverage | Config |
| --- | --- | --- | --- |
| [Seed replicate](../documents/records/qwen9b/dev19-recovery.md#seed-replicate) | Repeat the full recovery matrix with seeds 29 and 31 to assess stability | 29 conditions × 19 tasks × 2 seeds = 1,102 cells; 8 groups | [`dev19-recovery-v2.json`](../configs/qwen9b/blackwell/dev19-recovery-v2.json) |
| [Retention frontier](../documents/records/qwen9b/dev19-frontier.md) | R-KV and AgentKV at 70/60/50/40/30%, never/fixed, plus full N=2; seed 17 | 21 conditions × 19 tasks = 399 cells; 7 groups | [`dev19-frontier-v1.json`](../configs/qwen9b/blackwell/dev19-frontier-v1.json) |
| [Trigger timing](../documents/records/qwen9b/dev19-trigger-timing.md) | R-KV and AgentKV 50%, fixed after 1, 2, 6 or 8 tools; seed 17 | 4 separate threshold configs × 2 methods × 19 tasks = 152 cells | [`dev19-trigger-v1/`](../configs/qwen9b/blackwell/dev19-trigger-v1/) |

The original seed-17 study supplies the threshold-4 and never comparisons for
trigger timing. Those are historical controls with potentially different I/O
conditions, not newly randomized concurrent controls. The frontier repeats 50%
as a consistency check; neither it nor the replicate can retune frozen test settings.

### Preserved unsuccessful launches

| Launch | Recorded outcome | Treatment in comparisons |
| --- | --- | --- |
| Initial seed replicate, November 10-11 | Stopped after 28 cells; shared-storage save/tool stalls consumed budgets | Whole launch void; no resume or pooled success estimate |
| Concurrent followups, November 11 | Up to 16 workers; severe AppWorld reset stalls; 152 trigger, 438 replicate and 57 frontier cells written before cancellation | All three launches void; these cells are not scored or pooled |
| Guarded trigger relaunch, November 11 | Stopped after 38 cells when saving delays exceeded the declared guard; queued replicate/frontier cancelled unstarted | Whole launch void; not selective removal of bad cells |
| Node-local storage smoke, November 11 | Two cells; 0.03 s save per cell, 0.5 s reset per attempt; 3/3 saved environments scored | Integration evidence outside the studies, not a task-success estimate |

The [execution history](../documents/records/qwen9b/dev19-recovery-design.md)
describes the switch to node-local storage and the timing guards. Lower I/O
costs can change how much inference fits into 120 seconds. Compare the
replications with that limitation in mind.

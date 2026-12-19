# Results and study notes

[Project overview](../README.md) · [Study index](../experiments/README.md) · [Reproduction guide](reproduce.md) · [GPU accounting](compute.md)

## What changed when the agent rebuilt its cache?

On the same L4 host, AgentKV at 50% retention solved **16/150** task–seed
pairs without recovery, **29/150** with Fixed@4 and **31/150** with Dynamic.
All 31 Dynamic successes came on the first attempt. Fixed@4 needed a retry
for two of its successes. Full cache ran on a different host.

<img src="records/qwen9b/figures/report/first-attempt.png" width="540" alt="First-attempt counts of 16, 27, 31 and 31 and oracle counts of 16, 29, 31 and 36 for Never, Fixed@4, Dynamic and full cache.">

Compared with Never, the oracle gains were **8.7 percentage points** with
Fixed@4 and **10.0 points** with Dynamic. Their pointwise 95% intervals were
[2.7, 15.3] and [4.7, 16.0]. Dynamic minus Fixed@4 was +1.3 points
[−3.3, 6.0]. The [bootstrap](records/qwen9b/l4-g4-test50/README.md) resamples
50 tasks 10,000 times, keeping seeds and policies together. Interruption rates
varied by policy. These intervals describe task variation within the recorded
runs and have no adjustment for testing many conditions.

![Oracle successes by retention and paired first-attempt gains and losses for all three selectors](records/qwen9b/figures/report/retention.png)

The top row counts either-attempt successes. In the bottom row, each bar
compares first attempts against Never on the same task and seed. Pairs solved
only with recovery appear above zero, pairs solved only without it below.
For AgentKV at 50%, Dynamic gained 17 and lost two. At 75% it gained ten
and lost 16. The [cell exports](../experiments/README.md#l4-run-map)
preserve these pairings.

### Recovery on held-out tasks (L4, 50 test tasks, three seeds)

Each entry gives oracle successes out of 50 at seeds 17 / 29 / 31. Up to
two attempts share 120 seconds. Fixed@4 fires after four tool calls. Dynamic
requires both three tool calls and 6,144 raw tokens. The control shared the
group 3 host with Never and Fixed@4. For speed and cost comparisons, see the
[host assignments and exceptions](compute.md#main-l4-experiment).

| Method | KV kept | Never rebuild | Fixed rebuild | Dynamic rebuild | Source |
| --- | ---: | --- | --- | --- | --- |
| Baseline: full cache | 100% | 13 / 11 / 12 | n/a | n/a | [control record](records/qwen9b/l4-fleet-full-control-status-2026-12-08.json) |
| StreamingLLM | 90% | 3 / 3 / 1 | 2 / 3 / 0 | 3 / 1 / 0 | [group 1](records/qwen9b/l4-fleet-g1-final-results-2026-12-09.json) |
| StreamingLLM | 75% | 0 / 0 / 0 | 1 / 0 / 0 | 0 / 0 / 0 | group 1 |
| StreamingLLM | 50% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | group 1 |
| StreamingLLM | 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | [group 2](records/qwen9b/l4-g2-test50/README.md) |
| R-KV | 90% | 11 / 9 / 9 | 13 / 13 / 9 | 10 / 11 / 9 | group 2 |
| R-KV | 75% | 9 / 10 / 13 | 9 / 10 / 9 | 11 / 12 / 10 | group 2 |
| R-KV | 50% | 0 / 0 / 0 | 1 / 0 / 3 | 4 / 0 / 1 | [group 3](records/qwen9b/l4-fleet-g3-status-2026-12-08.json) |
| R-KV | 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | group 3 |
| AgentKV | 90% | 16 / 11 / 18 | 13 / 13 / 14 | 16 / 13 / 18 | group 3 |
| AgentKV | 75% | 11 / 13 / 14 | 11 / 15 / 16 | 10 / 11 / 11 | [group 4](records/qwen9b/l4-g4-test50/README.md) |
| AgentKV | 50% | 6 / 4 / 6 | 10 / 11 / 8 | 10 / 9 / 12 | group 4 |
| AgentKV | 25% | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | group 4 |

The [team grid](records/qwen9b/l4-g2-test50/team-grid.csv) contains all 36
conditions and 5,400 scored cells, with first-attempt counts alongside oracle
counts. The full-cache reference adds 150 cells. A separate
[pilot](records/qwen9b/l4-pilot-rkv90fixed-results-2026-12-07.json) on the
group 1 machine recorded 14 / 13 / 9 for R-KV 90% with Fixed@4. Group 2
measured 13 / 13 / 9 for the same condition. The rented host for group 3
Dynamic decoded about 2% faster than the Google machine on a two-task pilot.

### Rebuilding earlier (L4, rebuild after 2 tool calls)

<img src="records/qwen9b/figures/report/early-trigger.png" width="540" alt="With Fixed@2, AgentKV solves 45 pairs at half retention, R-KV six and StreamingLLM zero.">

The [follow-up](followups.md) kept the tasks, seeds and budget and moved
the fixed rebuild from four calls to two. Entries give oracle successes out of
50 for seeds 17 / 29 / 31. Each method ran on a different host. We ran
[StreamingLLM](records/qwen9b/l4-fixed2-gcp-sl-results-2026-12-09.json) on Google Cloud,
[R-KV](records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json) on Modal and
[AgentKV](records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json) on Vast.ai.

| KV kept | StreamingLLM | R-KV | AgentKV |
| ---: | --- | --- | --- |
| 90% | 1 / 1 / 1 | 13 / 11 / 14 | 17 / 12 / 14 |
| 75% | 1 / 0 / 0 | 9 / 11 / 11 | 14 / 15 / 12 |
| 50% | 0 / 0 / 0 | 3 / 1 / 2 | 15 / 14 / 16 |
| 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 |

AgentKV at 50% recorded 45/150 with Fixed@2 and 29/150 with Fixed@4.
No other condition moved by more than four cells. For R-KV and AgentKV
the two triggers ran on different hosts, so we cannot isolate trigger timing.

### Raising the budget (L4, 1,800 seconds)

<img src="records/qwen9b/figures/report/deadline.png" width="540" alt="AgentKV rises from 45 to 69 successes and StreamingLLM from 3 to 31 with the longer deadline.">

We repeated two Fixed@2 conditions at 1,800 seconds on Google Cloud.
The shorter AgentKV run was on Vast.ai, so its increase may also reflect
the host change. The [cell export](records/qwen9b/uncapped-gcp-cells-2026-12-14.csv)
gives successes out of 50 by seed (17 / 29 / 31). All 300 cells finished
within budget. See the [timing correction](compute.md#correction-to-the-1800-second-record)
for the original summary's double counting.

| Condition | 120 seconds | 1,800 seconds | Total of 150 |
| --- | --- | --- | --- |
| AgentKV, 50% kept | 15 / 14 / 16 | 24 / 23 / 22 | 45 to 69 (+24) |
| StreamingLLM, 90% kept | 1 / 1 / 1 | 11 / 11 / 9 | 3 to 31 (+28) |

The four plots above come from the report's LaTeX figures. The
[follow-up totals](records/qwen9b/figures/presentation/additional-counts.csv)
and [grid](records/qwen9b/l4-g2-test50/team-grid.csv) also drive the
[presentation charts](records/qwen9b/figures/presentation/README.md).

## Additional evidence

### Eviction timing on development tasks

On an RTX A6000 we changed when AgentKV first evicted entries at 50%
retention. On 38 additional variants from 19 development families, waiting
until the whole prompt had been read raised oracle success from 18/114 to
46/114 without recovery. The family-bootstrap interval for the change was
[12.3, 37.7] percentage points. With eviction deferred, Fixed@4 solved 42/114.
The [schedule study](records/qwen9b/a6000-dev57-schedule.md) also records
differences in decoding speed. These variants are separate from the 50
held-out tasks above.

### The A6000 mirror (cluster RTX A6000, 50 test tasks, three seeds)

The same grid on finer retention steps: 57 conditions, 8,550 cells. Tasks
solved out of 50 at seeds 17 / 29 / 31. The fixed rebuild fires after 4 tool
calls. A `-` marks a condition and seed that was lost or could not be scored;
it is not a zero. The never-rebuild controls ran at 80%, 50% and 25% only.

| Method | Policy | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 25% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AgentKV | never | n/a | 18 / 16 / 19 | n/a | n/a | 8 / 13 / 8 | n/a | n/a | 0 / 0 / 0 |
| AgentKV | fixed | 17 / 20 / 15 | 17 / 16 / 15 | 19 / 18 / 18 | 15 / 19 / 19 | 13 / 16 / 12 | 9 / 10 / 4 | 0 / 1 / 1 | 1 / 1 / 0 |
| AgentKV | dynamic | - / 14 / 20 | 18 / 16 / 19 | - / 18 / 19 | 21 / 16 / 20 | 11 / 13 / 15 | 8 / 6 / 6 | 3 / 4 / 0 | 0 / 1 / 1 |
| R-KV | never | n/a | 12 / 15 / 17 | n/a | n/a | 2 / 1 / 4 | n/a | n/a | 0 / 0 / 0 |
| R-KV | fixed | 15 / 15 / 18 | 14 / 17 / 18 | 13 / 14 / 14 | 9 / 12 / 11 | 3 / 5 / 1 | 3 / 3 / 1 | 0 / 0 / 1 | 0 / 0 / 0 |
| R-KV | dynamic | 15 / 15 / 15 | 13 / 18 / 17 | 14 / 12 / 15 | 7 / 7 / 11 | 2 / 1 / 2 | 0 / 1 / 2 | 0 / 0 / 0 | - / 0 / 0 |
| StreamingLLM | never | n/a | 0 / 0 / 0 | n/a | n/a | 0 / 0 / 0 | n/a | n/a | 0 / 0 / 0 |
| StreamingLLM | fixed | 8 / 4 / 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / - / 0 | 0 / - / 0 | 0 / - / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| StreamingLLM | dynamic | 6 / 2 / 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

The never and fixed rows are from the
[scoring-repair record](records/qwen9b/insomnia-mirror-scoring-repair-results-2026-12-13.json).
The dynamic rows combine that record, which holds 1,950 of the 3,600 dynamic
cells, with the
[second scoring repair](records/qwen9b/insomnia-mirror-scoring-repair2-results-2026-12-14.json),
which adds 1,500. Both records hold oracle counts per condition and seed and
no per-cell export, so the mirror has no first-attempt counts or paired
intervals.

### Earlier compression study (Blackwell, 50 test tasks, one seed)

First-attempt and oracle successes out of 50, never rebuilding. From the
[fifty-task compression study](records/qwen9b/test50-final.md).

| KV kept | StreamingLLM | R-KV | AgentKV |
| ---: | ---: | ---: | ---: |
| 90% | 8 / 8 | 11 / 12 | 2 / 2 (CUDA failures) |
| 80% | 0 / 0 | 13 / 15 | 7 / 9 |
| 70% | 0 / 0 | 12 / 15 | 6 / 9 |
| 60% | 0 / 0 | 6 / 9 | 4 / 4 |
| 50% | 0 / 0 | 1 / 1 | 5 / 7 |
| 40% | 0 / 0 | 0 / 2 | 3 / 6 |
| 30% | 0 / 0 | 0 / 0 | 0 / 0 |
| 25% | 0 / 0 | 0 / 0 | 0 / 0 |

The full cache solved 15 of 50 with one attempt, and 12 on the first attempt
and 14 by either of two. R-KV at 80% and 70% is 2 points above that, with an
interval of -10 to +14, so it is not a measured improvement.

### Memory and speed

- **KV memory.** The model keeps 32 KiB of KV per token: 512 MiB at 16,384
  tokens, and 128 MiB at 25% retention.
- **Total VRAM.** In the [8K L4 capacity check](records/qwen9b/l4-baseline.json),
  peak device memory reached 20.05 GiB with full cache and 18.58 GiB
  with StreamingLLM or AgentKV at 25% retention.
  In the [16K check](../experiments/qualification.md), rebuilding restores
  the full 512 MiB of attention KV temporarily, and peak VRAM reaches 20.05 GiB.
- **Speed.** On the L4 the agent decodes about 11 to 13 tokens per second in
  the runs we measured, and a rebuild at the full 16,384-token context takes
  21 to 23 seconds.

## Measurement and quality checks

A main-grid cell starts from the task's initial state and pairs one condition
with one task and seed. Attempts share a 120-second wall-clock budget.
Timeouts, out-of-memory attempts and interrupted attempts count as failures
and get no replacement. The AppWorld evaluator runs offline after all attempts
of a run and never feeds back into the agent. Differences whose interval
includes zero are reported as unresolved, not as equal. Results from different
GPU cohorts remain separate. Cross-host differences are descriptive.

The [L4 qualification](records/qwen9b/l4-fleet-full-control-status-2026-12-08.json)
included 23 in-process checks and a process-interruption check. We ran a
reference check of the backend against plain Transformers (logit cosine
0.99902 on the L4, top-10 overlap 0.8 against a gate of 0.7) and verified that the engine refused
rebuilds that would exceed the memory cap. Frozen configurations are
checked by digest before each run. The original Blackwell AgentKV 90%
condition suffered CUDA errors. We retained it separately. A
[corrective replication](records/qwen9b/test50-cuda-repair.md)
of five conditions gives AgentKV 90% 10 of 50 with no
CUDA errors.

## Comparison with published results

The [literature map](taxonomy.md) explains the design choices. The original
papers used different models, workloads and metrics. Our comparisons address
whether their findings carry over to a tool-using agent with a deadline.

| Method | Published result | COMET observation and interpretation |
| --- | --- | --- |
| [StreamingLLM](https://arxiv.org/abs/2309.17453) | Stable long streams with four sinks and a recent window, up to 22.2× faster than sliding-window recomputation. | At best 7/150 oracle successes in the main grid. Our selector uses 16 sinks and original positions. Stable language modeling need not preserve exact tool arguments. The longer deadline also helped, so eviction alone cannot explain the failures. |
| [R-KV](https://arxiv.org/abs/2505.24133) | Near full-cache accuracy at about 10% retention on mathematical reasoning. | At 50%, R-KV solved 0/150 without recovery and at most 5/150 with recovery in the main grid. A tool may return a needed identifier just once. Selection also consumes time, and we have no longer-deadline R-KV control. |
| [AgentKV](https://arxiv.org/abs/2609.14872) | A 5.5-point average advantage over R-KV across two models and six task domains. | At 50% without recovery, AgentKV solved 16/150 and R-KV 0/150 on separate L4 hosts. Our fractional schedule starts during prompt processing. With the [reference trigger](records/qwen9b/a6000-dev57-published-schedule.md) and 4,096 entries, AgentKV solved 63/171 dev cells versus 62 for full cache. |

## What limits success?

- **Information loss.** Rebuilding with StreamingLLM drops the middle of the
  transcript again. At 120 seconds, nearly all its successes in the main grid
  came at 90% retention. Even content-based selection struggled at 25%.
- **Recovery versus retries.** In a [separate retry study](records/qwen9b/a6000-dev38-retry-arms.md)
  at equal occupied KV, one rebuilt attempt led two compressed attempts by
  2.1 points with Fixed@4 and 0.9 with Dynamic. Both intervals included zero.
  Each attempt received its own time allowance, so the two-attempt arm had
  twice the total time.
- **GPU headroom.** Halving the KV cache at the context limit saves 256 MiB
  against roughly 20 GiB of total device memory. The engine must still fit
  the full prefill and temporary workspace during recovery. We tested one
  sequence per GPU.
- **Time.** Of 150 first attempts per setting, 113 timed out for
  [StreamingLLM 90% with Fixed@2](records/qwen9b/l4-fixed2-gcp-sl-cells-2026-12-09.csv),
  95 for [R-KV 50% without recovery](records/qwen9b/l4-fleet-g3-cells-2026-12-10.csv)
  and 44 for [full cache](records/qwen9b/l4-fleet-full-control-cells-2026-12-09.csv).
  More time helped both longer-deadline conditions, but the 16,384-token
  context limit remained.

## Failures and scope

- The [Qwen3-8B pilot](../experiments/legacy.md#corrected-appworld-scoring-and-prompt-comparison)
  had no successes, prompting the model change.
- A CUDA failure cascade affected the original Blackwell AgentKV 90% condition.
  Across the [compression study](records/qwen9b/test50-final.md), 462 of 1,300
  cells exceeded the deadline by more than a second amid shared-storage stalls.
- Spot machine interruptions remain in the results. The A6000 mirror has
  six missing condition–seed combinations, shown above.
- There is no full-cache control for the A6000 test mirror or the longer
  deadline. The primary comparison covers one model, one benchmark and a
  fixed deadline. Oracle success is an upper bound because a deployed agent
  cannot consult the evaluator to choose a passing attempt.

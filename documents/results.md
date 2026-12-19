# Results and study notes

[Project overview](../README.md) · [Study index](../experiments/README.md) · [Reproduction guide](reproduce.md) · [GPU accounting](compute.md)

## What changed when the agent rebuilt its cache?

On the same L4 host, AgentKV at 50% retention reached **10.7%** oracle
success without recovery, **19.3%** with Fixed@4 and **20.7%** with Dynamic.
Every Dynamic success came on the first attempt. Fixed@4 needed a retry
for two pairs. Full cache ran on a different host.

<img src="records/qwen9b/figures/report/first-attempt.png" width="540" alt="First-attempt counts of 16, 27, 31 and 31 and oracle counts of 16, 29, 31 and 36 for Never, Fixed@4, Dynamic and full cache.">

Compared with Never, the oracle gains were **8.7 percentage points** with
Fixed@4 and **10.0 points** with Dynamic. Their pointwise 95% intervals were
[2.7, 15.3] and [4.7, 16.0]. Dynamic minus Fixed@4 was +1.3 points
[−3.3, 6.0]. We compute differences before rounding the rates.
The [bootstrap](records/qwen9b/l4-g4-test50/README.md) resamples
50 tasks 10,000 times, keeping seeds and policies together. Interruption rates
varied by policy. These intervals describe task variation within the recorded
runs and have no adjustment for testing many conditions.

![Oracle successes by retention and paired first-attempt gains and losses for all three selectors](records/qwen9b/figures/report/retention.png)

The top row counts oracle successes. In the bottom row, each bar
compares first attempts against Never on the same task and seed. Pairs solved
only with recovery appear above zero, pairs solved only without it below.
For AgentKV at 50%, Dynamic gained 17 and lost two. At 75% it gained ten
and lost 16. The [cell exports](../experiments/README.md#l4-run-map)
preserve these pairings.

### Recovery on held-out tasks (L4, 50 test tasks, three seeds)

Each entry gives **first-attempt / oracle success rates** across 150
task–seed pairs (seeds 17, 29 and 31). Oracle success counts a pair if
either attempt passes. Up to two attempts share 120 seconds. Fixed@4 fires
after four tool calls. Dynamic requires both three tool calls and 6,144 raw
tokens. The control shared the group 3 host with Never and Fixed@4. For
speed and cost comparisons, see the
[host assignments and exceptions](compute.md#main-l4-experiment).

| Method | KV kept | Never | Fixed@4 | Dynamic | Source |
| --- | ---: | --- | --- | --- | --- |
| Baseline: full cache | 100% | 20.7% / 24.0% | n/a | n/a | [control record](records/qwen9b/l4-fleet-full-control-cells-2026-12-09.csv) |
| StreamingLLM | 90% | 4.7% / 4.7% | 3.3% / 3.3% | 2.7% / 2.7% | [group 1](records/qwen9b/l4-fleet-g1-final-results-2026-12-09.json) |
| StreamingLLM | 75% | 0.0% / 0.0% | 0.7% / 0.7% | 0.0% / 0.0% | group 1 |
| StreamingLLM | 50% | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% | group 1 |
| StreamingLLM | 25% | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% | [group 2](records/qwen9b/l4-g2-test50/README.md) |
| R-KV | 90% | 18.7% / 19.3% | 22.0% / 23.3% | 16.7% / 20.0% | group 2 |
| R-KV | 75% | 21.3% / 21.3% | 18.0% / 18.7% | 20.7% / 22.0% | group 2 |
| R-KV | 50% | 0.0% / 0.0% | 2.7% / 2.7% | 2.0% / 3.3% | [group 3](records/qwen9b/l4-fleet-g3-status-2026-12-08.json) |
| R-KV | 25% | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% | group 3 |
| AgentKV | 90% | 24.0% / 30.0% | 22.7% / 26.7% | 24.7% / 31.3% | group 3 |
| AgentKV | 75% | 22.0% / 25.3% | 24.0% / 28.0% | 18.0% / 21.3% | [group 4](records/qwen9b/l4-g4-test50/README.md) |
| AgentKV | 50% | 10.7% / 10.7% | 18.0% / 19.3% | 20.7% / 20.7% | group 4 |
| AgentKV | 25% | 0.0% / 0.0% | 1.3% / 1.3% | 1.3% / 1.3% | group 4 |

The [team grid](records/qwen9b/l4-g2-test50/team-grid.csv) contains first-attempt
and oracle counts by seed for all 36 conditions and 5,400 scored cells.
The full-cache reference adds 150 cells. A separate
[pilot](records/qwen9b/l4-pilot-rkv90fixed-results-2026-12-07.json) on the
group 1 machine recorded 24.0% oracle success for R-KV 90% with Fixed@4.
Group 2 measured 23.3% for the same condition. The rented host for group 3
Dynamic decoded about 2% faster than the Google machine on a two-task pilot.

### Rebuilding earlier (L4, rebuild after 2 tool calls)

<img src="records/qwen9b/figures/report/early-trigger.png" width="540" alt="With Fixed@2, AgentKV solves 45 pairs at half retention, R-KV six and StreamingLLM zero.">

The [follow-up](followups.md) kept the tasks, seeds and budget and moved
the fixed rebuild from four calls to two. Entries give **first-attempt /
oracle / retry-only success rates** across 150 pairs. Retry-only is the
share that passed only on the second attempt. Each method ran on a different
host. We ran [StreamingLLM](records/qwen9b/l4-fixed2-gcp-sl-results-2026-12-09.json) on Google Cloud,
[R-KV](records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json) on Modal and
[AgentKV](records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json) on Vast.ai.

| KV kept | StreamingLLM | R-KV | AgentKV |
| ---: | --- | --- | --- |
| 90% | 1.3% / 2.0% / 0.7% | 24.7% / 25.3% / 0.7% | 23.3% / 28.7% / 5.3% |
| 75% | 0.7% / 0.7% / 0.0% | 19.3% / 20.7% / 1.3% | 25.3% / 27.3% / 2.0% |
| 50% | 0.0% / 0.0% / 0.0% | 3.3% / 4.0% / 0.7% | 28.0% / 30.0% / 2.0% |
| 25% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.0% | 0.7% / 0.7% / 0.0% |

AgentKV at 50% reached 30.0% oracle success with Fixed@2 and 19.3% with Fixed@4.
No other condition changed by more than 2.7 percentage points. For R-KV and AgentKV
the two triggers ran on different hosts, so we cannot isolate trigger timing.

### Raising the budget (L4, 1,800 seconds)

<img src="records/qwen9b/figures/report/deadline.png" width="540" alt="AgentKV rises from 45 to 69 successes and StreamingLLM from 3 to 31 with the longer deadline.">

We repeated two Fixed@2 conditions at 1,800 seconds on Google Cloud.
The shorter AgentKV run was on Vast.ai, so its increase may also reflect
the host change. Each row covers 150 pairs. All 300 cells in the
[longer run](records/qwen9b/uncapped-gcp-cells-2026-12-14.csv)
finished within budget. See the
[timing correction](compute.md#correction-to-the-1800-second-record)
for the original summary's double counting.

| Condition | Deadline (s) | First attempt | Oracle | Median time per cell (s) |
| --- | ---: | ---: | ---: | ---: |
| AgentKV, 50% kept | 120 | 28.0% | 30.0% | 120 |
| AgentKV, 50% kept | 1,800 | 33.3% | 46.0% | 181 |
| StreamingLLM, 90% kept | 120 | 1.3% | 2.0% | 120 |
| StreamingLLM, 90% kept | 1,800 | 12.7% | 20.7% | 430 |

The four plots above come from the report's LaTeX figures. The
[follow-up totals](records/qwen9b/figures/presentation/additional-counts.csv)
and [grid](records/qwen9b/l4-g2-test50/team-grid.csv) also drive the
[presentation charts](records/qwen9b/figures/presentation/README.md).

## Additional evidence

### Eviction timing on development tasks

On an RTX A6000 we changed when AgentKV first evicted entries at 50%
retention. On 38 additional variants from 19 development families, waiting
until the whole prompt had been read raised oracle success from 15.8% to
40.4% without recovery and reduced mean peak KV from 213 to 170 MiB (20%).
The gain was 24.6 percentage points (95% family-bootstrap interval
[12.3, 37.7]). With eviction deferred, Fixed@4 reached 36.8% oracle success.
The [schedule study](records/qwen9b/a6000-dev57-schedule.md) also records
differences in decoding speed. These variants are separate from the 50
held-out tasks above.

### The A6000 mirror (cluster RTX A6000, 50 test tasks, three seeds)

The finer grid covers 57 conditions and 8,550 cells. Entries count oracle
successes out of 50 tasks at seeds 17 / 29 / 31. Fixed@4 rebuilds after four
tool calls. A `-` marks missing or unscorable results for that seed, never a zero.
The never-rebuild controls ran at 80%, 50% and 25% only.

| Method | Policy | 90% | 80% | 70% | 60% | 50% | 40% | 30% | 25% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AgentKV | Never | n/a | 18 / 16 / 19 | n/a | n/a | 8 / 13 / 8 | n/a | n/a | 0 / 0 / 0 |
| AgentKV | Fixed@4 | 17 / 20 / 15 | 17 / 16 / 15 | 19 / 18 / 18 | 15 / 19 / 19 | 13 / 16 / 12 | 9 / 10 / 4 | 0 / 1 / 1 | 1 / 1 / 0 |
| AgentKV | Dynamic | - / 14 / 20 | 18 / 16 / 19 | - / 18 / 19 | 21 / 16 / 20 | 11 / 13 / 15 | 8 / 6 / 6 | 3 / 4 / 0 | 0 / 1 / 1 |
| R-KV | Never | n/a | 12 / 15 / 17 | n/a | n/a | 2 / 1 / 4 | n/a | n/a | 0 / 0 / 0 |
| R-KV | Fixed@4 | 15 / 15 / 18 | 14 / 17 / 18 | 13 / 14 / 14 | 9 / 12 / 11 | 3 / 5 / 1 | 3 / 3 / 1 | 0 / 0 / 1 | 0 / 0 / 0 |
| R-KV | Dynamic | 15 / 15 / 15 | 13 / 18 / 17 | 14 / 12 / 15 | 7 / 7 / 11 | 2 / 1 / 2 | 0 / 1 / 2 | 0 / 0 / 0 | - / 0 / 0 |
| StreamingLLM | Never | n/a | 0 / 0 / 0 | n/a | n/a | 0 / 0 / 0 | n/a | n/a | 0 / 0 / 0 |
| StreamingLLM | Fixed@4 | 8 / 4 / 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / - / 0 | 0 / - / 0 | 0 / - / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| StreamingLLM | Dynamic | 6 / 2 / 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

The never and fixed rows are from the
[scoring-repair record](records/qwen9b/insomnia-mirror-scoring-repair-results-2026-12-13.json).
The dynamic rows combine that record, which holds 1,950 of the 3,600 dynamic
cells, with the
[second scoring repair](records/qwen9b/insomnia-mirror-scoring-repair2-results-2026-12-14.json),
which adds 1,500. Both records hold oracle counts per condition and seed and
no per-cell export, so the mirror has no first-attempt counts or paired
intervals.

### Earlier compression study (Blackwell, 50 test tasks, one seed)

First-attempt / oracle success rates across 50 tasks, never rebuilding.
From the [fifty-task compression study](records/qwen9b/test50-final.md).

| KV kept | StreamingLLM | R-KV | AgentKV |
| ---: | ---: | ---: | ---: |
| 90% | 16.0% / 16.0% | 22.0% / 24.0% | 4.0% / 4.0% (CUDA failures) |
| 80% | 0.0% / 0.0% | 26.0% / 30.0% | 14.0% / 18.0% |
| 70% | 0.0% / 0.0% | 24.0% / 30.0% | 12.0% / 18.0% |
| 60% | 0.0% / 0.0% | 12.0% / 18.0% | 8.0% / 8.0% |
| 50% | 0.0% / 0.0% | 2.0% / 2.0% | 10.0% / 14.0% |
| 40% | 0.0% / 0.0% | 0.0% / 4.0% | 6.0% / 12.0% |
| 30% | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% |
| 25% | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% |

Full cache reached 30.0% with one attempt. With two allowed, first-attempt
success was 24.0% and oracle success was 28.0%. R-KV at 80% and 70% led the
latter by 2.0 percentage points, with an interval of −10 to +14, so it is
not a measured improvement.

### Memory and speed

- **KV memory.** The model keeps 32 KiB of KV per token: 512 MiB at 16,384
  tokens, and 128 MiB at 25% retention.
- **Total VRAM.** In the [8K L4 capacity check](records/qwen9b/l4-baseline.json),
  peak device memory reached 20.05 GiB with full cache and 18.58 GiB
  with StreamingLLM or AgentKV at 25% retention.
  In the [16K check](../experiments/qualification.md), rebuilding restores
  the full 512 MiB of attention KV temporarily, and peak VRAM reaches 20.05 GiB.
- **Speed.** On the L4, AgentKV without recovery decoded about 13 tokens per
  second at 25–75% retention. Rebuilding at the full 16,384-token context
  took 21 to 23 seconds across selectors.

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
0.99902 on the L4, top-10 overlap 80% against a gate of 70%) and verified
that the engine refused rebuilds that would exceed the memory cap. Frozen
configurations are checked by digest before each run. The original Blackwell AgentKV 90%
condition suffered CUDA errors. We retained it separately. A
[corrective replication](records/qwen9b/test50-cuda-repair.md)
of five conditions gives AgentKV 90% an oracle success rate of 20.0% with
no CUDA errors.

## Comparison with published results

The [literature map](taxonomy.md) explains the design choices. The original
papers used different models, workloads and metrics. Our comparisons address
whether their findings carry over to a tool-using agent with a deadline.

| Method | Published result | COMET observation and interpretation |
| --- | --- | --- |
| [StreamingLLM](https://arxiv.org/abs/2309.17453) | Stable long streams with four sinks and a recent window, up to 22.2× faster than sliding-window recomputation. | At best 4.7% oracle success in the main grid. Our selector uses 16 sinks and original positions. Stable language modeling need not preserve exact tool arguments. The longer deadline also helped, so eviction alone cannot explain the failures. |
| [R-KV](https://arxiv.org/abs/2505.24133) | Near full-cache accuracy at about 10% retention on mathematical reasoning. | At 50% retention, R-KV reached 0.0% oracle success without recovery and at most 3.3% with recovery in the main grid. A tool may return a needed identifier just once. Selection also consumes time, and we have no longer-deadline R-KV control. |
| [AgentKV](https://arxiv.org/abs/2609.14872) | A 5.5-point average advantage over R-KV across two models and six task domains. | At 50% without recovery, oracle success was 10.7% for AgentKV and 0.0% for R-KV on separate L4 hosts. Our fractional schedule starts during prompt processing. With the [reference trigger](records/qwen9b/a6000-dev57-published-schedule.md) and 4,096 entries per head, AgentKV reached 36.8% oracle success across 57 dev tasks versus 36.3% for full cache. |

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

# Results and study notes

[Project overview](../README.md) · [Study index](README.md) · [Reproduction guide](reproduce.md)

The main evidence is the 36-condition L4 grid below. The later sections retain separate follow-ups, development runs, and earlier or incomplete cohorts for provenance. Do not pool these cohorts.

## 4. Results

### Recovery on held-out tasks (L4, 50 test tasks, three seeds)

Tasks solved out of 50 at seeds 17 / 29 / 31. Oracle success over at most two
attempts in 120 seconds. The fixed rebuild fires after 4 tool calls. Each
group of the fleet ran on its own machine and carries its own never-rebuild
rows.

| Method | KV kept | Never rebuild | Fixed rebuild | Dynamic rebuild | Source |
| --- | ---: | --- | --- | --- | --- |
| Baseline: full cache | 100% | 13 / 11 / 12 | n/a | n/a | [control record](../documents/records/qwen9b/l4-fleet-full-control-status-2026-12-08.json) |
| StreamingLLM | 90% | 3 / 3 / 1 | 2 / 3 / 0 | 3 / 1 / 0 | [group 1](../documents/records/qwen9b/l4-fleet-g1-final-results-2026-12-09.json) |
| StreamingLLM | 75% | 0 / 0 / 0 | 1 / 0 / 0 | 0 / 0 / 0 | group 1 |
| StreamingLLM | 50% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | group 1 |
| StreamingLLM | 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | [group 2](../documents/records/qwen9b/l4-g2-test50/README.md) |
| R-KV | 90% | 11 / 9 / 9 | 13 / 13 / 9 | 10 / 11 / 9 | group 2 |
| R-KV | 75% | 9 / 10 / 13 | 9 / 10 / 9 | 11 / 12 / 10 | group 2 |
| R-KV | 50% | 0 / 0 / 0 | 1 / 0 / 3 | 4 / 0 / 1 | [group 3](../documents/records/qwen9b/l4-fleet-g3-status-2026-12-08.json) |
| R-KV | 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | group 3 |
| AgentKV | 90% | 16 / 11 / 18 | 13 / 13 / 14 | 16 / 13 / 18 | group 3 |
| AgentKV | 75% | 11 / 13 / 14 | 11 / 15 / 16 | 10 / 11 / 11 | [group 4](../documents/records/qwen9b/l4-g4-test50/README.md) |
| AgentKV | 50% | 6 / 4 / 6 | 10 / 11 / 8 | 10 / 9 / 12 | group 4 |
| AgentKV | 25% | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | group 4 |

The table is complete: 36 conditions and 5,400 scored cells. The
[team grid](../documents/records/qwen9b/l4-g2-test50/team-grid.csv) lists every
condition with its first-attempt counts, and a
[line plot](../documents/records/qwen9b/figures/l4-recovery-lines.png) draws it. The four charts of
the final presentation, with the script that redraws them, are in the
[presentation figures](../documents/records/qwen9b/figures/presentation/README.md).
Before the fleet started, a pilot on the group 1 machine
ran R-KV at 90% with the fixed rebuild and solved 14 / 13 / 9
([record](../documents/records/qwen9b/l4-pilot-rkv90fixed-results-2026-12-07.json));
group 2 measured 13 / 13 / 9 for the same condition. The dynamic rows of group
3 ran on a rented L4 host that decoded about 2% faster than the Google machine
on the team's two-task pilot, so they are not strictly comparable with the
other two columns of that group.

### Rebuilding earlier (L4, rebuild after 2 tool calls)

The same tasks, seeds and budget, with the fixed rebuild moved from 4 tool
calls to 2. Tasks solved out of 50 at seeds 17 / 29 / 31. Each method ran on a
different host, so differences between columns include the host. The records:
[StreamingLLM](../documents/records/qwen9b/l4-fixed2-gcp-sl-results-2026-12-09.json) on Google Cloud,
[R-KV](../documents/records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json) on Modal and
[AgentKV](../documents/records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json) on Vast.ai.

| KV kept | StreamingLLM | R-KV | AgentKV |
| ---: | --- | --- | --- |
| 90% | 1 / 1 / 1 | 13 / 11 / 14 | 17 / 12 / 14 |
| 75% | 1 / 0 / 0 | 9 / 11 / 11 | 14 / 15 / 12 |
| 50% | 0 / 0 / 0 | 3 / 1 / 2 | 15 / 14 / 16 |
| 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 |

Summed over the three seeds and set against the rebuild after 4 calls in the
table above, the earlier rebuild lifts AgentKV at 50% from 29 to 45 of 150
cells. No other condition moves by more than 4 cells. For R-KV and AgentKV the
two triggers ran on different hosts, so the comparison is a lead, not a
controlled result.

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
[scoring-repair record](../documents/records/qwen9b/insomnia-mirror-scoring-repair-results-2026-12-13.json).
The dynamic rows combine that record, which holds 1,950 of the 3,600 dynamic
cells, with the
[second scoring repair](../documents/records/qwen9b/insomnia-mirror-scoring-repair2-results-2026-12-14.json),
which adds 1,500. Both records hold oracle counts per condition and seed and
no per-cell export, so the mirror has no first-attempt counts or paired
intervals.

### Raising the budget (L4, 1,800 seconds)

To separate the method from the time limit, two rebuild-after-2 conditions
were rerun with 1,800 seconds per cell and everything else unchanged. Tasks
solved out of 50 at seeds 17 / 29 / 31, from the
[run record](../documents/records/qwen9b/uncapped-gcp-results-2026-12-14.json).
Both 1,800-second runs were on Google Cloud. The 120-second AgentKV run was on Vast.ai, so that row changes host as
well as budget.

| Condition | 120 seconds | 1,800 seconds | Total of 150 |
| --- | --- | --- | --- |
| AgentKV, 50% kept | 15 / 14 / 16 | 24 / 23 / 22 | 45 to 69 (+24) |
| StreamingLLM, 90% kept | 1 / 1 / 1 | 11 / 11 / 9 | 3 to 31 (+28) |

### Earlier compression study (Blackwell, 50 test tasks, one seed)

First-attempt and oracle successes out of 50, never rebuilding. From the
[fifty-task compression study](../documents/records/qwen9b/test50-final.md).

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
- **Total VRAM.** It barely moves. On the L4 the peak is 20.05 GiB with the
  full cache and 18.58 GiB with StreamingLLM or AgentKV at 8,192 tokens,
  because weights dominate. See the [qualification entry](../experiments/qualification.md).
- **Speed.** On the L4 the agent decodes about 11 to 13 tokens per second in
  the runs we measured, and a rebuild at the full 16,384-token context takes
  21 to 23 seconds.

**How we measured:** one cell is one task, condition and seed, started from
the task's initial state. Its attempts share one 120-second wall-clock budget;
timeouts, out-of-memory attempts and interrupted attempts count as failures
and get no replacement. The AppWorld evaluator runs offline after all attempts
of a run and never feeds back into the agent. Differences whose interval
includes zero are reported as unresolved, not as equal. Results from different
GPU models or hosts are shown side by side and never pooled.

**Quality check:** every host passed the same qualification before its first
task: 23 in-process checks and a process-interruption check, including a
reference check of the backend against plain Transformers (logit cosine
0.99902 on the L4, top-10 overlap 0.8 against a gate of 0.7) and a refusal of
any rebuild that would exceed the memory cap. Frozen configurations are
checked by digest before each run. The AgentKV 90% cell of the compression
study failed with CUDA errors and is kept and flagged; a
[corrective replication](../documents/records/qwen9b/test50-cuda-repair.md)
of five conditions gives AgentKV 90% 10 of 50 with no
CUDA errors.

**Compared with the papers:**

| Method | Paper reports | We measured | Why they agree or differ |
| --- | --- | --- | --- |
| StreamingLLM | Stable long streams with 4 sink tokens and a recent window; up to 22.2x faster than sliding-window recomputation ([arXiv 2309.17453](https://arxiv.org/abs/2309.17453)) | At 120 seconds, 0 to 8 of 50 at 90% retention and at most 1 of 50 below it, on every device and policy | Different job. Everything between the first tokens and the recent window is dropped, and that is where an agent's instructions, tool documents and earlier tool results sit. A rebuild drops the same span again. |
| R-KV | Close to full-cache accuracy at about 10% of the cache on reasoning benchmarks ([arXiv 2505.24133](https://arxiv.org/abs/2505.24133)) | 9 to 18 of 50 at 80% and above, about the full cache's level (11 to 18 where we measured it); 0 to 5 at 50%; at most 1 at 30% and below | Likely the workload. The paper compresses a reasoning model's own chain of thought, which is highly redundant; an agent's context holds instructions and tool output that later steps need. Our wall-clock budget also charges R-KV's selection time, and the 1,800-second rerun had no R-KV condition to separate the two. |
| AgentKV | Matches recency-based methods at half their KV budget; 5.5 points above R-KV on average ([arXiv 2609.14872](https://arxiv.org/abs/2609.14872)) | Above R-KV at 50% without a rebuild on every device (L4: 6 / 4 / 6 against 0 / 0 / 0; A6000: 8 / 13 / 8 against 2 / 1 / 4). With the paper's trigger and a 4,096-entry budget it solves 63 of 171 dev cells against 62 for the full cache | Same direction. Our default schedule evicts while a block is still being read, which the paper's does not, and that costs most of the lost success. See the [published-schedule study](../documents/records/qwen9b/a6000-dev57-published-schedule.md). |

**Main finding:** one rebuild is a conditional gain. On 50 held-out tasks it
helps AgentKV at 50% retention on both devices (L4: 16 of 150 cells without a
rebuild, 29 with the fixed policy and 31 with the dynamic one, against 36 for
the full cache; +8.7 and +10.0 points with both intervals above zero; A6000:
29, 41 and 39). Rebuilding after 2 tool calls instead of 4 raises the L4
figure to 45, on a different host. A rebuild makes no clear difference at 75%
to 90%, where little was lost, and it does not rescue StreamingLLM, or R-KV at
50% and below. The 120-second budget shapes every one of these scores: with
1,800 seconds and the rebuild after 2 calls, AgentKV at 50% rises from 45 to
69 of 150 and StreamingLLM at 90% from 3 to 31. Whether one rebuilt attempt
beats two compressed attempts at equal memory is unresolved on 57 dev tasks:
+0.9 to +4.9 points, with every interval including zero.

## 5. Discussion

![First-attempt and oracle success against KV removed, fifty-task compression study](../documents/records/qwen9b/figures/test50-final-aggressivity-y50.png)

- **Where each method works.** AgentKV degrades most gracefully and still
  solves tasks at 50% retention. R-KV holds up at 70% and above and fades
  through 60% to a few tasks at 50%. StreamingLLM solves almost nothing below
  90% retention. No method solves more than 2 of 50 at 25%.
- **Where a rebuild pays.** In the middle, and for a selector that ranks by
  content. At 75% to 90% retention there is little to recover, and at 25% a
  rebuilt cache is compressed again to the same small size. On 38 new dev
  tasks the gain at 50% was confirmed: 18 of 114 cells without a rebuild, 31
  and 32 with one, against 42 for the full cache
  ([record](../documents/records/qwen9b/a6000-dev38-recovery.md)).
- **Why StreamingLLM cannot be rescued.** A rebuild reapplies the same
  retention rule, so the same middle of the transcript is evicted again. The
  method solves tasks only at 90% retention, where the recent window still
  covers most of a trajectory.
- **A context-sensitive trigger does not beat a tool-call count.** Where both
  are scored, the fixed and dynamic policies land within a few tasks of each
  other (AgentKV at 50% on the A6000: 13 / 16 / 12 and 11 / 13 / 15), as they
  did on dev (31 against 32 of 114).
- **An earlier rebuild helps in one place.** Rebuilding after 2 tool calls
  instead of 4 lifts AgentKV at 50% retention from 29 to 45 of 150 cells, so
  it holds its 90% level (43) down to 50%; the full-cache control, on another
  host, solved 36. No other condition moves by more than 4 cells, and the
  change alters neither the order of the methods nor the fate of the weak
  ones. The two triggers ran on different hosts, so this is a lead and not a
  controlled comparison; a
  [dev pilot](../documents/records/qwen9b/a6000-dev19-timing/README.md) found
  the first or second call best.
- **Much of the loss is the eviction schedule.** Compacting the first turn
  once after it is read, with no rebuild, solved 46 of 114 dev cells against
  18 for the default schedule
  ([record](../documents/records/qwen9b/a6000-dev57-schedule.md)). The default
  schedule is our backend's, not the AgentKV paper's.
- **Memory saved is small in total.** At the full context, halving the KV
  cache saves about 256 MiB of roughly 20 GiB. The saving matters for how many agents fit beside the
  weights, not for one agent on one GPU.
- **Time is the binding limit.** Timeouts at the 120-second budget end a
  large share of attempts: of 150 first attempts on the L4, 113 timed out for
  StreamingLLM at 90% with the rebuild after 2 calls, 95 for R-KV at 50% with
  no rebuild and 44 for the full cache. With 1,800
  seconds the two rerun conditions gain 6 to 10 tasks per seed, and the limit
  moves to the 16,384-token context. A slower host or a slower selector
  therefore lowers success by itself, and every score here is a score at a
  stated budget.

What did not work, and the limits of the comparison:

- The Qwen3-8B agent solved nothing, which forced the model change.
- One compression-study cell was lost to a CUDA failure cascade, and 462 of
  its 1,300 cells overran the budget because of shared-storage stalls.
- Spot machines were reclaimed mid-run; each interrupted attempt is kept as a
  failure.
- On the A6000 mirror, three fixed-policy conditions at seed 29 (StreamingLLM
  at 40%, 50% and 60%) were lost to a disk-quota failure, and three
  dynamic-policy conditions at seed 17 (AgentKV at 90% and 70%, R-KV at 25%)
  could not be scored. They are reported as missing, not as zero.
- The 1,800-second rerun covers two conditions and no R-KV condition. No
  full-cache control ran on the A6000 mirror or at 1,800 seconds; the
  full-cache reference on test tasks is the L4 control and the Blackwell
  study.
- Oracle success assumes the passing attempt can be picked, and most completed
  attempts fail, so it overstates what a deployed agent would deliver.
- One model, one benchmark, and results from different GPU models or hosts are
  never pooled.

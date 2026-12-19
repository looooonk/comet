# SLLM Final Project: COMET

**Co-Optimizing Memory Efficiency and Test-Time Compute for KV-Cache Eviction with Recovery**

> **Course:** COMS E6998 008 Scaling LLMs: Systems, Optimization, and Emerging Paradigms, Columbia University
> **Semester:** Fall 2026
> **Instructor:** Dr. Kaoutar El Maghraoui

How should an AI agent spend limited time and memory: remembering more, trying
again, or recovering information it has discarded? COMET measures that
trade-off for Qwen3.5-9B on AppWorld, a benchmark of tasks that require an
agent to use apps and tools.

---

## Team

- **Team ID:** T05
- **Theme:** own theme: KV cache compression against test-time compute for
  agents, combining week 6 (KV cache compression), week 10 (test-time compute)
  and week 11 (agent systems and their cost)
- **Members:**
  - Yihan Bai (yb2643, GitHub: @GordonBai)
  - Henry He (sh4421, GitHub: @HenryWashuHe)
  - Yenna Hwang (th3213, GitHub: @looooonk)
  - Shangchen (Chad) Cai (sc5386, GitHub: @sc5386)

### Contribution statements

As on the Contributions slide of the final presentation:

- **Yihan Bai:** Ran AgentKV trials and analyzed failed tool calls.
- **Henry He:** Tested eviction schedules and ran the full-cache control.
- **Yenna Hwang:** Built the inference pipeline and combined the L4 results.
- **Shangchen (Chad) Cai:** Tested recovery after two calls across all three
  methods.

## Links

| Item | Link |
| --- | --- |
| Repository | https://github.com/looooonk/comet |
| Final paper | `deliverables/T05_SLLM_Final_Paper.pdf` (not in the repository yet) |
| Final presentation | [Google Slides](https://docs.google.com/presentation/d/14JWwgxJZwaVS-ETwVL1zq35MbbZdZJuAoa0GDf3SMpI/edit); `deliverables/T05_SLLM_Final_Presentation.pptx` is not in the repository yet |
| Experiment tracking | [Experiment ledger](experiments/README.md) and [dated evidence records](documents/records/README.md), in place of a dashboard |
| Proposal | [`documents/proposal.pdf`](documents/proposal.pdf) |

---

## 1. Theme and questions

Compressing the KV cache frees memory and can pay for more attempts at a task,
but only if the agent still remembers enough to act. COMET asks how to divide
one fixed budget of time and memory between keeping cached history, rebuilding
it, and trying again. This matters for scaling agents: their contexts grow
with every tool call, and the cache is the part of serving cost that grows
with them.

- **Q1.** For each eviction method, can a rebuild triggered by observable
  signals (tool-call count, context length) beat never rebuilding at matched
  retention, time budget and memory cap?
- **Q2.** How does task success vary with the eviction method, the retention
  rate and the recovery policy together, and where in that grid does a rebuild
  change the answer?
- **Q3.** How much of what the grid measures is the method, and how much is
  the time budget that every cell shares?

**Changes since the proposal:**

- **Questions.** Q1 is the proposal's first question. Its second compared
  compressed best-of-N with full-cache best-of-N under one budget; the final
  paper widens that to the whole grid (Q2) and adds the budget question (Q3),
  after timeouts turned out to be the most common failure. The budget-matched
  comparison is only partly answered, by the L4 full-cache control and the
  dev-split retry studies.
- **Model.** Qwen3-8B became Qwen3.5-9B. The Qwen3-8B agent solved none of its
  dev pilots (0 of 6 in each arm after a scoring repair), which left no
  success for compression to reduce. See the [legacy entry](experiments/legacy.md).
- **Engine.** Mini-SGLang does not support Qwen3.5, so every method runs in
  one Transformers backend that uses the same pinned AgentKV selectors. See
  the [backend decision](documents/hybrid-backend.md).
- **Hardware.** One A100 80GB became several separately qualified cohorts,
  because A100 availability could not be relied on: L4 at a 21 GiB cap, and
  RTX PRO 6000 Blackwell, RTX A6000 and A100 at 24 GiB. Cohorts are never
  pooled.
- **Retention grid and trigger.** The 80%, 50% and 25% anchors were widened to
  90% through 25% on the cluster and to 90%, 75%, 50% and 25% on the L4. The
  fixed rebuild, frozen at 4 tool calls, was also run at 2.
- **Added questions.** When the first turn is evicted, how early to rebuild,
  and whether one rebuilt attempt beats two compressed ones at equal memory.
  These are dev-split and exploratory.

## 2. Map of the field

Methods are grouped by the signal each one uses to decide what stays in the
cache, as in the final paper's taxonomy.

| Category | Problem it addresses | Core papers |
| --- | --- | --- |
| Position-based retention | Bound the cache at no scoring cost: keep the first tokens and a recent window | [StreamingLLM](https://arxiv.org/abs/2309.17453) |
| Attention-importance eviction | Keep the tokens that later queries attended to most | [H2O](https://arxiv.org/abs/2306.14048), [SnapKV](https://arxiv.org/abs/2404.14469) |
| Structure-aware allocation | Layers and heads need different amounts of history; split the budget by their role | [PyramidKV](https://arxiv.org/abs/2406.02069), [DuoAttention](https://arxiv.org/abs/2410.10819) |
| Redundancy-aware selection | Ranking by importance alone keeps near-duplicates; keep tokens that are important and distinct | [R-KV](https://arxiv.org/abs/2505.24133) |
| Phase-aware selection for agents | An agent's queries change with its phase (prompt, reasoning, tool call, tool response); score against every phase | [AgentKV](https://arxiv.org/abs/2609.14872) |
| Quantization | Shrink each cached value instead of the number of entries; combines with any row above | [KIVI](https://arxiv.org/abs/2402.02750) |
| Test-time compute | Extra compute at inference raises accuracy when it is spent on the limiting factor | [Snell et al.](https://arxiv.org/abs/2408.03314) |
| Recovery (this project) | Eviction is lossy; re-read the full transcript once, mid-attempt, and reapply the eviction rule | Not evaluated by the eviction papers above, to our knowledge |

We run one method from each of three categories: StreamingLLM, R-KV and
AgentKV. The [proposal](documents/proposal.pdf) surveys neighboring work
(ShotKV, RLKV, ACON, Plan and Budget, THROW, Murakkab), and the
[taxonomy](documents/taxonomy.md) places COMET's own design in the map.

## 3. Methods and setup

| Method | Category | Why we chose it | Implementation and version |
| --- | --- | --- | --- |
| Baseline: full KV cache, BF16 | n/a | Reference for success and cost without eviction, as one attempt and as best of two | Transformers 5.22.2 hybrid backend, eviction disabled |
| StreamingLLM | Position-based retention | The cheapest policy; tests whether the first tokens and recent observations are enough | Selector from `kv-management-minisgl` at `254c57b`; keeps at least 16 entries |
| R-KV | Redundancy-aware selection | Tests whether keeping important, non-redundant states preserves the benefit of more attempts | Same pin; keeps at least 8 entries; redundancy computed in row tiles to fit the L4 cap |
| AgentKV | Phase-aware selection for agents | The only method designed for agents; tests whether keeping earlier evidence helps later actions | Same pin; keeps at least 24 entries; reference code at `agentkv` `b5280b7` |
| Recovery (ours): never, fixed or dynamic rebuild | Cache rebuild policy | The project's question: rebuild the cache once, or spend the budget on more attempts | [`src/comet/policies.py`](src/comet/policies.py), [`src/comet/runner.py`](src/comet/runner.py) |

What each method keeps: StreamingLLM keeps both ends of the cache, the first
entries and the most recent ones, and evicts the middle. R-KV ranks cached
keys by the attention of recent queries and drops near-duplicates. AgentKV
keeps up to 8 queries from each of an agent's four phases (prompt, reasoning,
tool call, tool result) and ranks cached keys against all of them.

The three methods share one engine, so they differ only in their selection
code. A rebuild re-reads the attempt's full raw transcript and reapplies the
retention policy. It does not undo tool actions or restart the task, and an
attempt can rebuild at most once. The fixed policy rebuilds after 4 tool
calls; a second L4 campaign moved that to 2. The dynamic policy rebuilds once
the attempt has made at least 3 tool calls and holds at least 6,144 context
tokens. Every rebuild is compared with the never-rebuild arm of the same
method at the same retention.

Every method and the baseline use the same setup:

- **Model:** Qwen3.5-9B, 9.65 billion parameters, BF16, pinned at revision
  `c2022362`.
- **Data or benchmark:** AppWorld at revision `42b5bcf3`, data version 0.2.0.
  Test results use 50 `test_normal` tasks, one per task family. Dev studies
  use 19, 38 or 57 dev tasks. AppWorld is downloaded, not committed; see its
  repository for the license.
- **Software:** Python 3.12, uv 0.13.0, PyTorch 2.9.1, Transformers 5.22.2,
  CUDA runtime 12.8. Exact pins are in
  [`dependencies.lock.json`](dependencies.lock.json), `uv.lock` and
  `infra/requirements/*.lock`.
- **Hardware:** one GPU per run. Each GPU model is its own cohort with its own
  total-VRAM cap: NVIDIA L4 (21 GiB), RTX PRO 6000 Blackwell (24 GiB), RTX
  A6000 (24 GiB) and A100 80GB (24 GiB). The L4 test results come from Google
  Cloud machines, Modal and a rented Vast.ai host; the A6000 test results from
  the university cluster.
- **Fixed settings:** batch size 1, attempts in sequence, 16,384-token context,
  prefill in 128-token chunks, a 120-second wall-clock budget shared by at
  most 2 attempts per task, temperature 0.7, top-p 0.8, at most 1,024 new
  tokens, thinking off. Model loading and scoring are outside the budget;
  resets, tool calls, saving and rebuilds are inside it.
- **Samples and seeds:** test studies run 50 tasks at seeds 17, 29 and 31 for
  each condition, 150 cells: 36 conditions in the L4 fleet grid, 12 in the L4
  rebuild-after-2 grid and 57 on the A6000 mirror (8,550 cells). The
  Blackwell compression study has one seed. Counts are reported per seed.
  Intervals are paired task bootstraps (10,000 draws; 2,000 in the fifty-task
  compression study), and dev studies add an interval that resamples whole
  task families.
- **Metrics:** oracle task success within budget (solved by any attempt, an
  upper bound that assumes the passing attempt can be picked), first-attempt
  success, attempts used, latency, decode throughput, peak KV memory, peak
  total VRAM and estimated FLOPs.
- **Compute used:** about 269 GPU-hours of charged cell time on the L4 test
  campaigns, summed from each cell's budget clock: 4.8 for the pilot, 172.1
  for the 36-condition grid, 4.4 for the full-cache control, about 58.5 for
  the rebuild-after-2 campaign (R-KV counted at its full 20-hour allowance)
  and 29.3 for the 1,800-second follow-up. The clock after a second attempt
  already includes the first, so per-attempt readings are not added together.
  The A6000 mirror adds about 244 by an estimate from cell counts and pace,
  and dev and tuning runs are outside these totals. Charged time is less than
  machine time: group 3 took 48.9 machine-hours on its L4, including 5.5
  hours of one stuck cell, and its full-cache control 4.5; the AgentKV leg of
  the rebuild-after-2 campaign was billed 42.7 hours, about 22 of them idle;
  the rebuild-or-retry dev study took 13.2 hours on a rented RTX A6000.

## 4. Results

### Recovery on held-out tasks (L4, 50 test tasks, three seeds)

Tasks solved out of 50 at seeds 17 / 29 / 31. Oracle success over at most two
attempts in 120 seconds. The fixed rebuild fires after 4 tool calls. Each
group of the fleet ran on its own machine and carries its own never-rebuild
rows.

| Method | KV kept | Never rebuild | Fixed rebuild | Dynamic rebuild | Source |
| --- | ---: | --- | --- | --- | --- |
| Baseline: full cache | 100% | 13 / 11 / 12 | n/a | n/a | [control record](documents/records/qwen9b/l4-fleet-full-control-status-2026-12-08.json) |
| StreamingLLM | 90% | 3 / 3 / 1 | 2 / 3 / 0 | 3 / 1 / 0 | [group 1](documents/records/qwen9b/l4-fleet-g1-final-results-2026-12-09.json) |
| StreamingLLM | 75% | 0 / 0 / 0 | 1 / 0 / 0 | 0 / 0 / 0 | group 1 |
| StreamingLLM | 50% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | group 1 |
| StreamingLLM | 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | [group 2](https://github.com/looooonk/comet/blob/dev/yenna/documents/records/qwen9b/l4-g2-test50/README.md), branch `dev/yenna` |
| R-KV | 90% | 11 / 9 / 9 | 13 / 13 / 9 | 10 / 11 / 9 | group 2 |
| R-KV | 75% | 9 / 10 / 13 | 9 / 10 / 9 | 11 / 12 / 10 | group 2 |
| R-KV | 50% | 0 / 0 / 0 | 1 / 0 / 3 | 4 / 0 / 1 | [group 3](documents/records/qwen9b/l4-fleet-g3-status-2026-12-08.json) |
| R-KV | 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | group 3 |
| AgentKV | 90% | 16 / 11 / 18 | 13 / 13 / 14 | 16 / 13 / 18 | group 3 |
| AgentKV | 75% | 11 / 13 / 14 | 11 / 15 / 16 | 10 / 11 / 11 | [group 4](https://github.com/looooonk/comet/tree/gordon/documents/records/qwen9b/l4-g4-test50), branch `gordon` |
| AgentKV | 50% | 6 / 4 / 6 | 10 / 11 / 8 | 10 / 9 / 12 | group 4 |
| AgentKV | 25% | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | group 4 |

The table is complete: 36 conditions and 5,400 scored cells. The
[team grid](https://github.com/looooonk/comet/blob/dev/yenna/documents/records/qwen9b/l4-g2-test50/team-grid.csv) on branch `dev/yenna` lists every
condition with its first-attempt counts, and a
[line plot](https://github.com/looooonk/comet/blob/dev/yenna/documents/records/qwen9b/figures/l4-recovery-lines.png) draws it. The four charts of
the final presentation, with the script that redraws them, are in the
[presentation figures](https://github.com/looooonk/comet/blob/dev/yenna/documents/records/qwen9b/figures/presentation/README.md)
on the same branch. Before the fleet started, a pilot on the group 1 machine
ran R-KV at 90% with the fixed rebuild and solved 14 / 13 / 9
([record](documents/records/qwen9b/l4-pilot-rkv90fixed-results-2026-12-07.json));
group 2 measured 13 / 13 / 9 for the same condition. The dynamic rows of group
3 ran on a rented L4 host that decoded about 2% faster than the Google machine
on the team's two-task pilot, so they are not strictly comparable with the
other two columns of that group.

### Rebuilding earlier (L4, rebuild after 2 tool calls)

The same tasks, seeds and budget, with the fixed rebuild moved from 4 tool
calls to 2. Tasks solved out of 50 at seeds 17 / 29 / 31. Each method ran on a
different host, so differences between columns include the host. The records:
[StreamingLLM](documents/records/qwen9b/l4-fixed2-gcp-sl-results-2026-12-09.json) on Google Cloud,
[R-KV](documents/records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json) on Modal and
[AgentKV](documents/records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json) on Vast.ai.

| KV kept | StreamingLLM | R-KV | AgentKV |
| ---: | --- | --- | --- |
| 90% | 1 / 1 / 1 | 13 / 11 / 14 | 17 / 12 / 14 |
| 75% | 1 / 0 / 0 | 9 / 11 / 11 | 14 / 15 / 12 |
| 50% | 0 / 0 / 0 | 3 / 1 / 2 | 15 / 14 / 16 |
| 25% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 |

Summed over the three seeds and set against the rebuild after 4 calls in the
table above, the earlier rebuild lifts AgentKV at 50% from 29 to 45 of 150
cells. No other condition moves by more than 3 cells. For R-KV and AgentKV the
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
[scoring-repair record](documents/records/qwen9b/insomnia-mirror-scoring-repair-results-2026-12-13.json).
The dynamic rows combine that record, which holds 1,950 of the 3,600 dynamic
cells, with the
[second scoring repair](documents/records/qwen9b/insomnia-mirror-scoring-repair2-results-2026-12-14.json),
which adds 1,500. Both records hold oracle counts per condition and seed and
no per-cell export, so the mirror has no first-attempt counts or paired
intervals.

### Raising the budget (L4, 1,800 seconds)

To separate the method from the time limit, two rebuild-after-2 conditions
were rerun with 1,800 seconds per cell and everything else unchanged. Tasks
solved out of 50 at seeds 17 / 29 / 31, from the
[run record](documents/records/qwen9b/uncapped-gcp-results-2026-12-14.json).
Both 1,800-second runs were on Google Cloud. The 120-second AgentKV run was on Vast.ai, so that row changes host as
well as budget.

| Condition | 120 seconds | 1,800 seconds | Total of 150 |
| --- | --- | --- | --- |
| AgentKV, 50% kept | 15 / 14 / 16 | 24 / 23 / 22 | 45 to 69 (+24) |
| StreamingLLM, 90% kept | 1 / 1 / 1 | 11 / 11 / 9 | 3 to 31 (+28) |

### Compression alone (Blackwell, 50 test tasks, one seed)

First-attempt and oracle successes out of 50, never rebuilding. From the
[fifty-task compression study](documents/records/qwen9b/test50-final.md).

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
  because weights dominate. See the [qualification entry](experiments/qualification.md).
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
[corrective replication](https://github.com/looooonk/comet/blob/dev/yenna/documents/records/qwen9b/test50-cuda-repair.md)
of five conditions on branch `dev/yenna` gives AgentKV 90% 10 of 50 with no
CUDA errors.

**Compared with the papers:**

| Method | Paper reports | We measured | Why they agree or differ |
| --- | --- | --- | --- |
| StreamingLLM | Stable long streams with 4 sink tokens and a recent window; up to 22.2x faster than sliding-window recomputation ([arXiv 2309.17453](https://arxiv.org/abs/2309.17453)) | At 120 seconds, 0 to 8 of 50 at 90% retention and at most 1 of 50 below it, on every device and policy | Different job. Everything between the first tokens and the recent window is dropped, and that is where an agent's instructions, tool documents and earlier tool results sit. A rebuild drops the same span again. |
| R-KV | Close to full-cache accuracy at about 10% of the cache on reasoning benchmarks ([arXiv 2505.24133](https://arxiv.org/abs/2505.24133)) | 9 to 18 of 50 at 80% and above, about the full cache's level (11 to 18 where we measured it); 0 to 5 at 50%; at most 1 at 30% and below | Likely the workload. The paper compresses a reasoning model's own chain of thought, which is highly redundant; an agent's context holds instructions and tool output that later steps need. Our wall-clock budget also charges R-KV's selection time, and the 1,800-second rerun had no R-KV condition to separate the two. |
| AgentKV | Matches recency-based methods at half their KV budget; 5.5 points above R-KV on average ([arXiv 2609.14872](https://arxiv.org/abs/2609.14872)) | Above R-KV at 50% without a rebuild on every device (L4: 6 / 4 / 6 against 0 / 0 / 0; A6000: 8 / 13 / 8 against 2 / 1 / 4). With the paper's trigger and a 4,096-entry budget it solves 63 of 171 dev cells against 62 for the full cache | Same direction. Our default schedule evicts while a block is still being read, which the paper's does not, and that costs most of the lost success. See the [published-schedule study](documents/records/qwen9b/a6000-dev57-published-schedule.md). |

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

![First-attempt and oracle success against KV removed, fifty-task compression study](documents/records/qwen9b/figures/test50-final-aggressivity-y50.png)

- **Where each method works.** AgentKV degrades most gracefully and still
  solves tasks at 50% retention. R-KV holds up at 70% and above and fades
  through 60% to a few tasks at 50%. StreamingLLM solves almost nothing below
  90% retention. No method solves more than 2 of 50 at 25%.
- **Where a rebuild pays.** In the middle, and for a selector that ranks by
  content. At 75% to 90% retention there is little to recover, and at 25% a
  rebuilt cache is compressed again to the same small size. On 38 new dev
  tasks the gain at 50% was confirmed: 18 of 114 cells without a rebuild, 31
  and 32 with one, against 42 for the full cache
  ([record](documents/records/qwen9b/a6000-dev38-recovery.md)).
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
  host, solved 36. No other condition moves by more than 3 cells, and the
  change alters neither the order of the methods nor the fate of the weak
  ones. The two triggers ran on different hosts, so this is a lead and not a
  controlled comparison; a dev pilot on branch `gordon` found the first or
  second call best.
- **Much of the loss is the eviction schedule.** Compacting the first turn
  once after it is read, with no rebuild, solved 46 of 114 dev cells against
  18 for the default schedule
  ([record](documents/records/qwen9b/a6000-dev57-schedule.md)). The default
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

## 6. Repository layout

```
.
|-- README.md
|-- LICENSE
|-- AGENTS.md                 # guidance for coding agents working in the repository
|-- pyproject.toml, uv.lock   # CPU environment, pinned
|-- dependencies.lock.json    # model, benchmark and engine revisions
|-- configs/                  # one versioned configuration per study and unit
|-- scripts/                  # setup, download, run, report and plot entry points
|-- infra/                    # GPU requirement locks, Slurm and cloud launchers
|-- patches/                  # patch for the legacy Mini-SGLang backend
|-- src/comet/                # runner, backends, AppWorld adapter, evaluator, analysis
|-- tests/
|-- experiments/              # the experiment ledger, a readable index of the studies
`-- documents/
    |-- proposal.pdf
    |-- setup.md, experiments.md, research-direction.md, hybrid-backend.md
    |-- validation/           # how to check a host before a run
    `-- records/              # dated results, compact evidence and figures
```

There is no `requirements.txt`, `results/` or `deliverables/` directory:
pins live in the lock files above, results in `documents/records/`, and the
paper and slides are still to be added.

## 7. How to reproduce

```bash
git clone https://github.com/looooonk/comet.git
cd comet
export COMET_REPO="$PWD"
export COMET_STORAGE=/path/to/persistent/storage
export COMET_ENV="$COMET_STORAGE/environments/comet-hybrid"
export COMET_APPWORLD_ROOT="$COMET_STORAGE/appworld"
source scripts/runtime_caches.sh
bash scripts/setup_runtime.sh hybrid "$COMET_ENV"
bash scripts/download_assets.sh "$COMET_ENV" "$COMET_APPWORLD_ROOT" --model-9b-hybrid
source scripts/activate_runtime.sh hybrid
export COMET_MODEL_PATH="$HF_HOME/hub/models--Qwen--Qwen3.5-9B/snapshots/c202236235762e1c871ad0ccb60c8ee5ba337b9a"
export COMET_MODEL="$COMET_MODEL_PATH"
comet doctor --gpu
```

**Requirements:** Python 3.12, uv 0.13.0, Linux x86_64 with a CUDA 12.x
toolkit and a C compiler, and one GPU with at least 24 GB. The model and the
AppWorld data are downloaded by the script above and are not committed.

**Main result:** these commands rerun one unit of the L4 test table, AgentKV
at 90% retention without a rebuild at seed 17 (16 of 50 in the table), in
about 4.8 hours on one NVIDIA L4:

```bash
export COMET_RUNTIME_PROFILE=hybrid
export COMET_CONFIG="$COMET_REPO/configs/qwen9b/l4/test50-recovery-mirror-v1-n3-seed17.json"
export COMET_RUN="$COMET_STORAGE/runs/l4-n3-seed17"
comet validate "$COMET_CONFIG"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
comet analyze "$COMET_RUN" --output "$COMET_RUN/analysis.json"
```

The other units of that table are the files
`configs/qwen9b/l4/test50-recovery-mirror-v1-{n,m,d}3-seed{17,29,31}.json`
(never, fixed and dynamic) and `test50-full-control-v1-seed{17,29,31}.json`.
Sampling is seeded, but the budget is wall-clock time, so a rerun on another
host can differ by a few tasks.

The compression figure can be redrawn from committed data in seconds, without
a GPU:

```bash
export COMET_ENV="$COMET_REPO/.venv-cpu"
bash scripts/setup_runtime.sh cpu "$COMET_ENV"
uv pip install --python "$COMET_ENV/bin/python" -e '.[plots]'
source scripts/activate_runtime.sh cpu
comet plot-aggressivity documents/records/qwen9b/analysis/test50-final-analysis.json \
  --y-limits 0 50 --output test50-compression.png
```

More detail: [setup](documents/setup.md), [running and scoring a study](documents/experiments.md),
[checking a host first](documents/validation/README.md) and the
[reproducibility guide](experiments/reproducibility.md).

**Large files and checkpoints:** not needed. Raw run directories with
transcripts and saved environments are kept in external project storage; the
records identify them by hash.

## 8. AI tool use

We used coding agents throughout, as the proposal planned. [AGENTS.md](AGENTS.md)
holds the rules those agents work under.

| Tool | What we used it for | Where | How we checked it |
| --- | --- | --- | --- |
| Claude and Codex | Helping with coding and with monitoring experiments | `src/comet/`, `scripts/`, `infra/` and the run records under `documents/records/` | Members reviewed the code and its behavior; unit tests and CI; a qualification run on each host before its tasks; scoring offline by the pinned evaluator |

## 9. License and citation

Released under the MIT License. See [`LICENSE`](LICENSE). Qwen3.5-9B,
AppWorld and the AgentKV selectors are not part of this repository and keep
their own licenses.

```bibtex
@misc{t052026sllm,
  title  = {COMET: Co-Optimizing Memory Efficiency and Test-Time Compute for KV-Cache Eviction with Recovery},
  author = {Cai, Shangchen and Bai, Yihan and He, Henry and Hwang, Yenna},
  year   = {2026},
  note   = {SLLM Fall 2026 Final Project, Columbia University},
  url    = {https://github.com/looooonk/comet}
}
```

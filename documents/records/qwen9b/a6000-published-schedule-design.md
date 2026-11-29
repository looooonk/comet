# AgentKV as published: draft design of a reference-schedule study

Drafted on November 28, 2026 at one contributor's request, who chose both
arms and the 4,096-entry budget the same day. **This is a draft, not a
declaration.** The two options, the configurations, the smoke gates and the
analysis are implemented and tested without a GPU. No arm has run and no
outcome of one exists. It becomes a declared design only when the
[steps below](#before-declaring) are done and it is committed as declared
before any execution. Everything here is exploratory train/dev
work outside the main experiment matrix, as
[exploratory-controls.md](../../exploratory-controls.md) defines. No
test-split run is authorized.

## Why

No compressed arm of the RTX A6000 cohort evicts the way the AgentKV paper
does. The cohort's default schedule evicts after every 128-token prefill
chunk, which exists only in the hybrid backend
([backend note](../../hybrid-backend.md#state-and-compaction-contract)). The
[schedule studies](a6000-dev57-schedule.md) found that this costs 24.6
points on the 38 new tasks. Their deferred arms read a block whole, but they
still evict after every generated token, to a target that is a fraction of
the transcript. The cohort therefore has no row that can be called AgentKV
as published, and a reader comparing it with the paper has nothing to
compare.

## The published schedule

Read from source at the pinned revisions and from the paper
(arXiv 2609.14872). The paper's appendices were read in summary only.

- **Trigger.** The paper states: "Online compression is triggered every 128
  decode tokens." In the pinned engine the count is of tokens generated in
  the current request and starts at zero each turn. The paper's prose does
  not say whether it resets. The engine never evicts while a prompt is read.
  With the reference experiments' settings it also does not evict directly
  after prefill or when a turn ends. The selection runs when the 128th token
  has been sampled, over a cache that holds the tokens before it.
- **Budget.** An absolute number of entries $B$ kept per layer and head. The
  paper's budgets run from 512 to 6,114 by task domain. No setting is a
  fraction of the context.
- **Not found in the paper.** Whether the model's thinking mode was on, and
  how many tokens a turn generates.

## What it would do on this agent

Design inputs, computed on November 28, 2026 from the cohort's saved
full-cache reference attempts, 339 attempts and 4,031 turns, before any run
of a new arm. The compact exports hold generated tokens per attempt and
response characters per turn, not generated tokens per turn. A turn's count
is therefore estimated from its response length at that arm's 3.68
characters per generated token.

- Across attempts, the median of generated tokens per turn is 54. An
  estimated 316 of the 4,031 turns, 7.8%, reach 128 generated tokens, and 53
  reach 256.
- 169 of the 339 attempts have at least one such turn. In the other 170 the
  published trigger would never fire and the arm would evict nothing.
- Where it fires, the first eviction comes at turn 7 (quartiles 6 to 9) of a
  median 10 turns. The estimated mean is 1.3 evictions per attempt. The
  every-turn arm of the schedule studies ran a median of 328.
- The first transcript is 3,342 to 3,393 tokens. Full-cache attempts end at
  a median of 8,994 tokens and at 13,139 at the 90th percentile. All 339 end
  above 4,096 tokens and 228 above 8,192.

An arm that follows the published trigger is therefore expected to stay
close to the full-cache arm. Until its first eviction it reads and generates
from the same cache, and about half its attempts are expected never to
evict. It does not hold a memory target. The trigger counts generated tokens
only. This agent's turns are short, and its context grows through tool
observations, which the trigger does not count.

## What changed

Two options in the hybrid backend, described in
[exploratory-controls.md](../../exploratory-controls.md#reference-schedule-and-entry-budget).
The configuration rejects them for the Mini-SGLang backend, and the runner
refuses an engine that cannot apply them.

- `eviction_schedule: "reference"`. Nothing is evicted while a block is read
  or when a turn ends. During decoding the selector runs when the number of
  tokens generated in the current generation call reaches a multiple of 128,
  in the pinned engine's order. The interval is the pinned engine's default
  and is not a setting of this study. Each selection is recorded with the
  call's count, and the trajectory records every call's prefilled and
  generated tokens.
- `entry_budget: B` on a condition. The target is $\min(n, B)$ entries per
  layer and head for a transcript of $n$ tokens, in place of a fraction of
  $n$. The selector and its mandatory floors are unchanged.

Two points were settled in implementation. A condition with a budget states
`retention: 1.0`, because no fraction limits its cache. A rebuild under the
reference schedule is rejected, because the pinned engine has none and what
it would evict is undefined.

**Both depart from the contract's retention definition.** The contract
defines retention as a fraction of what full-cache inference stores at the
same step. An entry budget is not a fraction, and the reference schedule
lets the cache exceed any target between evictions. Report such an arm by
its budget and by the entries it actually held, never as a retention
percentage.

## Proposed study

One study on the cohort's 57 dev tasks, run as two configurations as the
schedule studies were and analyzed together:
[`dev19-published-v1.json`](../../../configs/qwen9b/a6000/dev19-published-v1.json)
on the first 19 tasks and
[`dev38-published-v1.json`](../../../configs/qwen9b/a6000/dev38-published-v1.json)
on the 38 confirmation tasks. It keeps Qwen3.5-9B, the v4 prompt,
sampling, seeds 17, 29 and 31, the 120-second shared budget, two attempts,
the 24 GiB cap, the markers and the retention measurement of the schedule
studies. AgentKV only, no rebuild, one budget of 4,096 entries.

| Arm | Schedule | Target | Cells |
| --- | --- | --- | ---: |
| A. Published, `agentkv_b4096_reference_never` | `reference` | $\min(n, 4096)$ | 171 |
| B. Published budget, held every turn, `agentkv_b4096_turn_never` | `turn` | $\min(n, 4096)$ | 171 |

Arm A is the row a reader will ask for. Arm B applies the same budget with
the `turn` schedule, the least strict schedule of this backend that holds a
target at every generated token. It is proposed because arm A is expected to
evict rarely. Arm B would be the cohort's only arm whose cache stops
growing, so its budget acts as a memory cap.

The budget is 4,096 for three reasons, all fixed before any run. It is among
the budgets the paper reports. It is 46% of the median full-cache transcript
at the end of an attempt, close to the cohort's 50% level there, and 31% at
the 90th percentile. And the whole first transcript fits inside it, so the
system prompt and the task statement are not candidates for eviction until
the transcript passes 4,096 tokens. At 32 KiB per token, 4,096 entries are
128 MiB of KV, against 512 MiB for a full 16,384-token cache.

Reference outcomes are the cohort's full-cache and streamed never arms from
source `6164ba9` and the two deferred never arms at 50% from source
`9033d07`. In oracle cells of 171 they solve 62, 28, 71 (every turn
deferred) and 67 (first turn deferred).

No rebuild arm is proposed. Under arm A the fixed rebuild comes at the
fourth tool call, before the expected first eviction, so it would recompute
a cache from which nothing has been evicted. That is a prediction from the
design inputs, not a result. A rebuild on arm B is a possible follow-up.

The schedule studies ran 570 cells in roughly 15 to 17 GPU-hours. By that
rate this study's 342 cells need about 9 to 10, which is an estimate.

## Hypotheses and analysis

All differences are in oracle success within the 120-second budget, paired
by task and seed within the A6000 cohort, on the 57 tasks. Each comparison
involves an arm with no outcome anywhere.

| | Comparison (AgentKV) | Expectation |
| --- | --- | --- |
| G1 | Arm A minus full cache | None declared |
| G2 | Arm A minus streamed at 50% with no rebuild | Positive |
| G3 | Arm A minus every turn deferred at 50% with no rebuild | None declared |
| G4 | Arm B minus every turn deferred at 50% with no rebuild | None declared |
| G5 | Arm B minus full cache | None declared |
| G6 | Arm B minus arm A | None declared |

G1 and G2 place the published schedule beside the two ends of the cohort.
They are read together with the entries arm A held: an arm that solves what
full cache solves while holding what full cache holds has saved nothing. G4
compares a fixed budget with a proportional one under the same schedule. G5
and G6 say what holding the published budget at every token costs.

Each comparison is reported with the shared analysis's paired task bootstrap
and with a 95% interval that resamples whole task families, 10,000 draws
each, unadjusted and with a Holm adjustment across G1 to G6. A comparison
counts as supported only when both intervals exclude zero, and for G2 only
in the expected direction. An interval that includes zero is unresolved, not
equivalence. The analysis is
[`scripts/report_published_schedule.py`](../../../scripts/report_published_schedule.py)
over `comet.declared`. It was run end to end on the existing exports on
November 28, 2026. Without exports of the new arms it reports all six
comparisons as unavailable. With two schedule arms relabelled as the new
ones, a stand-in that is not a result, it completes and reproduces the
reference counts above.

Reported descriptively, without a criterion:

- The six comparisons on first-attempt success, and on the 19, the 38 and
  the 57 tasks separately.
- Per arm, the entries held: the token-averaged share of the full cache
  attended to, peak KV bytes, compactions per attempt, the share of attempts
  with no eviction, the share of generation calls that reached the interval
  and the call of the first selection. The export of the new arms carries
  these through `comet.eviction_profile.export_fields`.
- For arm A, how many first attempts without an eviction match the
  full-cache reference attempt at the same task and seed in transcript
  length and generated tokens.
- `system_prompt_retained` and `task_statement_retained` at the first action
  and at the end of the attempt.
- Attempts per cell, attempt seconds, generated tokens, decode throughput,
  compaction seconds, how attempts open, rejected logins, every runtime
  failure and per-cell charged I/O.

Expected size, recorded so it cannot be adjusted afterward. Arm A is
expected to solve about what full cache solves, 62 of 171, because half its
attempts are expected never to evict. That puts G1 near zero and G2 near +20
points. Family intervals in the 57-task analyses were 6 to 16 points either
side, so G1 and G3 are likely to stay unresolved, which would not show
equivalence. There is no pilot for arm B and no expectation of sign. It
holds less than a 50% arm on long transcripts and everything on transcripts
under 4,096 tokens.

## Execution

The two options are new code, so the study runs from a new source pin with
its own managed runtime, qualified with the same live checks as the cohort.
The in-process checks are in `tests/test_reference_schedule.py`, which the
hybrid qualification runs:

- The reference schedule selects nothing during prefill or at the end of a
  turn. It selects exactly when a call's generated-token count reaches a
  multiple of 128, and the count restarts with each call.
- With an entry budget the target is $\min(n, B)$, and no selection leaves
  more than $B$ entries.
- The `turn` schedule with an entry budget holds $\min(n, B)$ at every
  generated token.
- Each option enters the policy fingerprint only when set. Both are refused
  for full-cache conditions and on the Mini-SGLang backend, a budget with a
  protected or unbudgeted prompt, and the reference schedule with a rebuild.

On November 28, 2026 they pass without a GPU, the selector-backed ones
against the pinned selectors on CPU, and three deliberately wrong triggers
fail them. That does not qualify the live path.

A smoke run on two tasks precedes the study and is kept outside it. The two
tasks are chosen from the saved full-cache attempts so that at least one has
a turn of 128 or more generated tokens. That is a choice by a design input,
not by an outcome.
[`published-smoke-v1.json`](../../../configs/qwen9b/a6000/published-smoke-v1.json)
uses `0d8a4ee_2` and `23cf851_2` at seed 17, the tasks of the earlier smoke
runs. In the saved full-cache first attempt at that seed, the fourth turn of
`23cf851_2` is estimated at 213 generated tokens on a transcript of about
6,500, and `0d8a4ee_2` has no turn estimated above 128. It runs the
unchanged AgentKV never arm and the two new arms, and must show that:

- in arm A, the recorded selections are exactly those the trigger makes
  over the attempt's recorded calls: each at a multiple of 128 generated
  tokens in its call, over the cache before that token is forwarded, none
  while a block is read and none skipped;
- in arm A, an attempt in which no call reaches 128 generated tokens records
  no retention event;
- in both new arms, every selection ends at exactly $\min(n, 4096)$;
- in arm B, every completed attempt ends holding $\min(n, 4096)$;
- the unchanged arm records neither option;
- at least one attempt of arm A records a selection, because a run in which
  the trigger never cut the cache has not exercised it.

`scripts/check_schedule_smoke.py --expect chunk reference turn` checks these
gates on the saved run.

It also compares arm A's first-attempt token stream with the full-cache
reference at the same task and seed up to arm A's first eviction, not as a
gate. Smoke outcomes are not results.

Before the design is declared, the character-based estimate above is to be
replaced by exact per-turn counts from the saved full-cache trajectories.
The compact exports do not hold them.

The study runs with the workers, node-local storage and guard limits of the
[cohort design](a6000-cohort-design.md). A study the guard stops is void as
a whole.

## Known in advance

- Arm A will not hold a memory target. Until its first eviction its peak
  memory is that of the full-cache arm, and no memory saving is claimed for
  it.
- The firing rates above are estimates from response characters.
- Arm B exceeds its budget while it reads a block, as every `turn` arm does.
- "As published" covers the trigger and the kind of budget. The arms run in
  the hybrid backend with Qwen3.5-9B on AppWorld, not in the paper's engine,
  models or benchmarks. The pinned engine does not support this model.
- The paper does not say whether its counter restarts each turn or whether
  thinking mode was on. This design follows the pinned engine. With longer
  turns the trigger would fire more often. That is a different agent
  configuration and is not run.
- The new arms would run from a later source and at a later time than the
  reference arms. Outcomes depend on wall-clock speed, so decode throughput
  is reported by arm.
- The reference outcomes on all 57 tasks are known. The 38 new tasks are
  variants of the 19 task families.
- R-KV and StreamingLLM under the published schedule are not run.
- One model, one benchmark, one budget, one device.

## Decided

On November 28, 2026 the contributor chose the study as drafted: both arms,
one budget of 4,096 entries. Not added: a second budget, which adds 342
cells (the paper's neighbouring values are 2,048 and 6,114, which are 23% and
68% of the median final transcript, and 2,048 is below the first transcript),
and a rebuild on arm B, which adds 171.

## Before declaring

1. **Exact turn lengths.** Replace the character-based estimates above, and
   confirm the choice of smoke tasks, with exact per-turn counts from the
   saved full-cache trajectories. They are in project storage, not in the
   compact exports.
2. **Live qualification.** The options have not run on a GPU. The source pin
   must pass the cohort's qualification with the new in-process checks.
3. **Team review.** An entry budget departs from the contract's retention
   definition, and the team has not reviewed this design.

## Status

Draft of November 28, 2026. Options, configurations, smoke gates and analysis
implemented and tested without a GPU the same day. Not declared, not
qualified on a GPU and not run.

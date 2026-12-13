# Dev confirmation of the policy kept by the memory-cap search, A100 80GB cohort

Declared on December 7, 2026, before any run of it and before any dev outcome
of a policy with an entry budget exists on this device. One contributor
authorized it and the team has not reviewed it. Exploratory dev work outside
the main experiment matrix. It does not open the test split.

## Why

The [memory-cap search](a100-cap-search-design.md) selects a policy on 87
train tasks, so its outcomes are in-sample. Its design says a kept policy is
confirmed once on the 57 dev tasks, against the baseline at the same budget
and also at 2,048 entries.

The first round kept one policy: AgentKV with one rebuild triggered by the
protocol-failure markers, 4 of 87 cells at seed 17 against a baseline that
solved 0, 1 and 2 at its three seeds. The text reminder also solved 4, which
equals the kept value and so was not kept. Four attempts solved 2, the first
turn deferred 1, and StreamingLLM and R-KV 0. This record confirms the kept
policy only. The reminder is not an arm here, so these runs cannot say
whether a gain comes from the recovered cache.

## Setup

- **Source.** The pin `728a8e33751431cac860ed8776a218d0c0443ffd`, qualified
  on this device on December 6
  ([compact evidence](validation/a100-cap24.json)).
- **Tasks.** The 57 dev tasks of the schedule studies: the 19 first tasks,
  then the 38 new ones. No train family is a dev family.
- **Settings.** Those of the search benchmark with only the split and the
  tasks changed: Qwen3.5-9B, the v4 prompt, sampling, the 120-second shared
  budget, two attempts, the 24 GiB cap, the 16,384-token context, the
  markers and the retention measurement. Seed 17.
- **Scoring.** The pinned AppWorld evaluator, offline, after all attempts of
  a run.

| Arm | Entries held | Rebuild | Run |
| --- | --- | --- | --- |
| Baseline | 1,024 | None | 1 |
| Kept policy | 1,024 | Once, on the protocol-failure markers | 1 |
| Baseline | 2,048 | None | 2 |
| Kept policy | 2,048 | Once, on the protocol-failure markers | 2 |

Every arm is AgentKV with the budget held every turn and two attempts.
Configurations:
[1,024 entries](../../../configs/qwen9b/a100/cap-confirmation/b1024-seed17.json)
and
[2,048 entries](../../../configs/qwen9b/a100/cap-confirmation/b2048-seed17.json).
The two conditions at 1,024 entries are identical to the search's baseline
and kept candidate.

## Reduced scope

The A6000 design planned this step with three seeds and a full-cache arm.
The cloud credit left covers one seed of the four arms: 228 cells, about 7
machine-hours. So there is one seed and no full-cache arm. If the
[schedule replication](a100-schedule-design.md)'s reference run executes,
its full-cache arm has the same settings and seed and is reported beside
these arms, without a comparison.

## Order of runs

1. The pair at 1,024 entries.
2. The pair at 2,048 entries.

A run starts only if the estimated credit left covers it and keeps about $6
in reserve. Both precede the replication's runs, by the contributor's
priority for a lead from the search.

## Declared comparisons

Both differences are in oracle success within the 120-second budget, paired
by task at seed 17 within this cohort, on the 57 tasks.

| | Comparison | Expectation |
| --- | --- | --- |
| K1 | Kept policy minus baseline at 1,024 entries | Positive |
| K2 | Kept policy minus baseline at 2,048 entries | None declared |

K1 is the confirmation: the search selected the policy at this budget. K2
asks whether the rebuild still matters at a milder cap, where the search did
not run.

- **Intervals.** The paired task bootstrap and a 95% interval that resamples
  whole task families, 10,000 draws each.
- **Support.** Both intervals exclude zero, in the expected direction for
  K1, and the Holm-adjusted family p-value is below 0.05. The adjustment
  counts both comparisons, including one the credit does not reach. An
  interval that includes zero is unresolved, not equivalence.
- **Script.**
  [`scripts/report_a100_cap_confirmation.py`](../../../scripts/report_a100_cap_confirmation.py),
  committed with this record and run end to end on stand-in exports.

Reported descriptively, without a criterion: both comparisons on
first-attempt success and on the 19 and the 38 tasks separately; the gain at
1,024 entries minus the gain at 2,048; attempts, statuses, attempts rebuilt,
rebuild seconds, attempt seconds, decode throughput and peak KV bytes by arm.

Expected size, recorded so it cannot be adjusted afterward. On the train
tasks the kept policy solved 4 of 87 cells at seed 17, and the baseline
solved 0, 1 and 2 at its three seeds. A difference of that size on 57 tasks
is two or three tasks and would stay unresolved. In a simulation on these
57 tasks with independent outcomes, 150 runs per case, this criterion
supported a 5-point difference in 8% of runs, a 10-point difference in 33%
to 46% and a 15-point difference in 45% to 55%. So K1 is more likely than
not to stay unresolved unless dev tasks separate the policies by more than
15 points. An unresolved K1 leaves the search's selection unconfirmed.

## Checks on every run

Every cell present and scored; the committed selection checks
(`scripts/check_schedule_smoke.py`) with zero violations; the budget and
schedule recorded on every attempt; no entries-held profile error. The
post-hoc I/O rule and the handling of a spot interruption are those of the
[memory-cap search](a100-cap-search-design.md#checks-on-every-run).

## Known in advance

- One seed. The 38 tasks are variants of the 19 task families.
- A rebuild holds the whole transcript before trimming back to the budget.
  On the train tasks the kept policy's peak cache was 222 MiB at the median
  against 117 MiB for the baseline. The arms are compared at equal entries
  held between rebuilds, not at equal peak cache.
- The two arms of a run execute one after the other on the same machine,
  baseline first.
- The policy was selected at 1,024 entries. Nothing was searched at 2,048.
- One model, one benchmark, one device.

## Status

The pair at 1,024 entries ran on December 7 and is
[reported](a100-cap-confirmation.md): K1 is unresolved. The pair at 2,048
entries is held and has no data.

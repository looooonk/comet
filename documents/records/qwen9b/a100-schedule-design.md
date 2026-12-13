# The eviction-schedule study repeated on the A100 80GB cohort

Declared on December 6, 2026, before any run of it and before any outcome of
a 50% arm on this device exists. One contributor authorized it and the team
has not reviewed it. Exploratory dev work outside the main experiment
matrix. It does not open the test split.

## Why

On the RTX A6000, AgentKV at 50% retention with the first turn compacted once
after it is read solved 46 of 114 cells on 38 new tasks with no rebuild,
against 18 for the default schedule, which compacts after every 128-token
prefill chunk ([record](a6000-dev57-schedule.md), comparison E1). That is the
only supported comparison of the [schedule studies](a6000-schedule-design.md).
It rests on one device, and its reference arms came from an earlier source
and carried no retention measurement.

The budget is wall-clock time, so a faster device completes more work per
attempt. This repeats the comparison on one NVIDIA A100 80GB, with every arm
from one source and one set of settings. It uses the cloud credit left after
the [memory-cap search](a100-cap-search-design.md) on this device.

Nothing here is paired or pooled with an A6000 result.

## Setup

- **Source.** The pin `728a8e33751431cac860ed8776a218d0c0443ffd`, qualified
  on this device on December 6
  ([compact evidence](validation/a100-cap24.json)). Its in-process checks
  include the schedule against the installed selectors.
- **Tasks.** The 57 dev tasks of the A6000 schedule studies: the 19 first
  tasks, then the 38 new ones.
- **Settings.** Those of the A6000 schedule study on the 38 tasks, with only
  the device name changed: Qwen3.5-9B, the v4 prompt, sampling, the
  120-second shared budget, two attempts, the 24 GiB cap, the 16,384-token
  context, the recovery thresholds, the markers and the retention
  measurement. Seeds 17, 29 and 31.
- **Scoring.** The pinned AppWorld evaluator, offline, after all attempts of
  a run.

| Arm | Schedule | Rebuild | Run group |
| --- | --- | --- | --- |
| Streamed, never | Default, per chunk | None | Pair |
| First turn deferred, never | `first_turn` | None | Pair |
| Full cache, two attempts | None | None | References |
| Streamed, fixed | Default, per chunk | Fixed | References |
| First turn deferred, fixed | `first_turn` | Fixed | References |

All compressed arms are AgentKV at 50%. Configurations:
[pair](../../../configs/qwen9b/a100/schedule/pair-seed17.json) and
[references](../../../configs/qwen9b/a100/schedule/refs-seed17.json) at seed
17, with one file per further seed beside them.

## Order of runs

The credit decides how much runs, so the order is fixed now and no outcome
changes it. One arm of 57 cells is estimated at 2 machine-hours.

1. Pair, seed 17.
2. References, seed 17.
3. Pair, seed 29.
4. Pair, seed 31.
5. References, seed 29.
6. References, seed 31.

A run starts only if the estimated credit left covers it and keeps about $6
in reserve. If the memory-cap search keeps a policy, its further runs go
first. About $40 is expected to remain after that search's first round,
which covers runs 1 to 3 and probably 4.

## Declared comparisons

All differences are in oracle success within the 120-second budget, paired
by task and seed within this cohort.

| | Comparison (AgentKV 50%) | Tasks | Expectation | A6000 |
| --- | --- | --- | --- | --- |
| R1 | First turn deferred, never, minus streamed, never | The 38 new | Positive | +24.6, supported |
| R2 | Streamed, fixed, minus streamed, never | 57 | Positive | +11.7, earlier studies |
| R3 | First turn deferred, fixed, minus first turn deferred, never | 57 | None declared | -4.1, unresolved |
| R4 | First turn deferred, never, minus full cache | 57 | None declared | +2.9, unresolved |
| R5 | First turn deferred, fixed, minus streamed, fixed | 57 | None declared | +7.0, unresolved |

R1 is the replication. It is declared on the 38 new tasks, as E1 was,
because the 19 first tasks produced the hypothesis. R2 asks whether a rebuild
repairs the default schedule here as it did on the A6000. R3 to R5 place the
deferred schedule against the rebuild and the full cache.

- **Seeds.** A comparison uses every seed that both of its arms completed.
  An incomplete seed of an arm is left out. Each comparison is evaluated
  once, when the runs end.
- **Intervals.** The paired task bootstrap and a 95% interval that resamples
  whole task families, 10,000 draws each.
- **Support.** Both intervals exclude zero, in the expected direction for R1
  and R2, and the Holm-adjusted family p-value is below 0.05. The adjustment
  counts all five comparisons, including any the credit does not reach. An
  interval that includes zero is unresolved, not equivalence.
- **Script.**
  [`scripts/report_a100_schedule.py`](../../../scripts/report_a100_schedule.py),
  committed with this record and run end to end on stand-in exports.

Reported descriptively, without a criterion: the five comparisons on
first-attempt success and on the 19, the 38 and the 57 tasks separately;
each compressed arm against full cache; the rebuild's gain with the first
turn deferred minus its gain when streamed; attempts, statuses, attempt
seconds, decode throughput, peak KV bytes and the retention of the system
prompt and task statement at the first action, by arm.

Expected size, recorded so it cannot be adjusted afterward. On the A6000 the
pair differed by 24.6 points on the 38 tasks over three seeds, with a family
interval of about 13 points either side. One seed here will be wider, so an
R1 under about 15 points is likely to stay unresolved at one seed. R3 to R5
were unresolved on the A6000 with three seeds and are expected to stay
unresolved here.

## Checks on every run

Every cell present and scored; the committed selection checks
(`scripts/check_schedule_smoke.py`) with zero violations, which for the
deferred arms include that the first compaction saw the whole first turn and
that a completed attempt ends holding exactly half its transcript; the
schedule recorded on every attempt. The post-hoc I/O rule and the handling
of a spot interruption are those of the
[memory-cap search](a100-cap-search-design.md#checks-on-every-run).

## Known in advance

- The reference arms may complete fewer seeds than the pair, so R2 to R5
  may rest on one seed.
- The pair and the references of one seed run hours apart on the same
  machine.
- A deferred arm exceeds its retention target while it reads the first turn.
  No peak-memory saving is claimed for it from its retention.
- The full-cache arm has not run with the retention measurement before. The
  measurement took 0.04 seconds per attempt in this device's first search
  run.
- The 38 tasks are variants of the 19 task families.
- One model, one benchmark, 50% retention, 128-token chunks, one device.

## Status

Declared. Nothing has run.

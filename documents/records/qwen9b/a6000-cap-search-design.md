# Policy under a memory cap: a measured search on train tasks

Declared on December 4, 2026, before any run of it. One contributor
authorized it and the team has not reviewed it. It is exploratory train/dev
work outside the main experiment matrix, as
[exploratory-controls.md](../../exploratory-controls.md) defines. It adds no
eviction method and changes no source: every policy it tries is a
configuration of options the pinned source already has. No test-split run is
authorized.

## Why

No arm of the RTX A6000 cohort was run where KV memory binds. At 50%
retention with eviction deferred to the end of each turn, AgentKV solved as
many dev cells as the full cache. The
[published-schedule study](a6000-published-schedule-design.md) adds one arm
that holds 4,096 entries, about 46% of the median final dev transcript. The
contributor's question is what to do when the cap does bind: rebuild the
cache from the transcript, or stay compressed and spend the time on more
attempts. This search looks for the best policy at such a cap, on tasks no
dev study used.

## Benchmark

- **Tasks.** The 87 train tasks of the 29 families other than the
  environment warmup's, at seed 17:
  [`cap-search/base.json`](../../../configs/qwen9b/a6000/cap-search/base.json).
  No family is a dev family.
- **Settings.** Those of `qwen9b-dev38-controls-a6000-v1`: Qwen3.5-9B, the v4
  prompt, sampling, the 120-second shared budget, the 24 GiB cap, the markers
  and the retention measurement. The source is the published-schedule
  study's pin.
- **Metric.** Oracle success within the budget, as a percentage of the 87
  cells. A timeout, an out-of-memory failure or any other failed attempt
  counts as a failure. Reported beside it: first-attempt success, attempts
  per cell, rebuilds, the token-averaged share of the full cache attended to
  and peak KV bytes.
- **Scoring.** The pinned AppWorld evaluator, offline, after all attempts of
  a run have finished. Nothing it produces reaches a running attempt.
- **The cap.** An `entry_budget` of $B$ entries per layer and head, held
  whenever a token is generated, which the `chunk`, `first_turn` and `turn`
  schedules do. A block that is read whole and a rebuild exceed $B$ until
  they are compacted, so peak KV memory is reported beside every policy and
  no policy is described by its budget alone. The `reference` schedule is
  excluded because it does not hold a budget.

## Calibration, before any optimization

[`cap-search/calibration-v1.json`](../../../configs/qwen9b/a6000/cap-search/calibration-v1.json)
runs the full cache and the baseline policy at 4,096, 2,048 and 1,024
entries, 348 cells. The baseline is AgentKV with the budget held every turn,
no rebuild and two attempts, the policy of the published-schedule study's
arm B.

- **Budget rule, fixed now.** The search runs at the largest of the three
  budgets whose baseline is at least 10 points below full cache. If none is,
  it runs at 1,024.
- **Noise.** The baseline at the chosen budget is repeated at seeds 29 and
  31. The sample standard deviation of the three single-seed values is the
  search's noise floor. On the saved dev runs one seed of 57 tasks varied by
  about 3 points.

## Search

One configuration is edited between runs. Open to change: the eviction
method among the three pinned selectors, the schedule among `chunk`,
`first_turn` and `turn`, the recovery policy with its thresholds, the text
reminder and the attempt limit from 1 to 4. Fixed: the budget $B$, tasks,
seed, prompt, sampling, time budget, VRAM cap, model, device and source.

- A policy is kept only if it beats the best kept one by more than the noise
  floor. A difference within twice the floor is settled by running both at
  seeds 29 and 31 and comparing three-seed means.
- Every run must pass the committed selection checks
  (`scripts/check_schedule_smoke.py`), record its budget on every attempt and
  score every cell. A run that does not is not a measurement.
- At most four workers run at once, and none while a declared study's
  workers run.
- The whole search, calibration included, may use about 50 A6000 GPU-hours
  and at most 15 logged runs. One evaluation is about 2.5 GPU-hours.

## What it can support

- Outcomes on the 87 tasks select a policy. They are not results, and the
  selected policy is in-sample on them.
- The single best kept policy is then run once on the 57 dev tasks at seeds
  17, 29 and 31, against the full cache and against the baseline policy at
  the same budget. Those comparisons are declared in their own record before
  that run, with the cohort's task and family bootstrap.
- One seed of 87 cells resolves only differences well above 3 points. A
  policy within the noise of the baseline is not shown to be equal to it.
- One model, one benchmark, one device, one budget.

## Status

Declared on December 4, 2026. As of December 6, 2026:

- **Calibration ran** as `a6000-capsearch-cal2` at seed 17, 348 cells,
  8.34 GPU-hours. The selection checks passed on 680 attempts with no
  violation.

  | Policy | Oracle success | First attempt | Median peak KV |
  | --- | --- | --- | --- |
  | Full cache | 30 of 87 (34.5%) | 27 | 305 MiB |
  | Baseline, 4,096 entries | 37 of 87 (42.5%) | 31 | 190 MiB |
  | Baseline, 2,048 entries | 24 of 87 (27.6%) | 18 | 149 MiB |
  | Baseline, 1,024 entries | 2 of 87 (2.3%) | 0 | 117 MiB |

- **Budget.** The baseline is 8.0 points above full cache at 4,096 entries,
  6.9 below at 2,048 and 32.2 below at 1,024. Only 1,024 meets the rule, so
  the search runs at $B = 1{,}024$. At that budget 117 of 174 attempts ended
  at the protocol failure limit: the baseline barely functions, and a result
  there may not carry over to a milder cap.
- **Added before any search run.** The dev confirmation also runs the best
  kept policy and the baseline at 2,048 entries.
- **Caveats on the calibration.** An earlier submission of the same
  configuration was stopped by the I/O guard after 23 cells and is void; it
  cost 0.95 GPU-hours. In the valid run one cell's final write was not
  mirrored, so its `completed` flag was set by hand before scoring; the
  attempts and outcomes are unchanged and the unrepaired file is kept. The
  full cache ran on one node and the three capped policies on another whose
  charged save and tool time was about 3 to 6 seconds higher per cell, a
  bias against the capped policies of about one cell.
- **Noise seeds queued, not started.**
  [`noise-b1024-seed29.json`](../../../configs/qwen9b/a6000/cap-search/noise-b1024-seed29.json)
  and
  [`noise-b1024-seed31.json`](../../../configs/qwen9b/a6000/cap-search/noise-b1024-seed31.json),
  87 cells each. No search run has been made.

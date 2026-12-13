# Policy under a memory cap on the A100 80GB cohort

Declared on December 6, 2026, before any search run on this device. It moves
the measured search of [the A6000 design](a6000-cap-search-design.md) to one
NVIDIA A100 80GB, because the A6000 queue will not start that search's next
jobs before December 14 and the paper is due on December 18. Exploratory,
authorized by one contributor, not team-reviewed, train tasks only. It does
not open the test split and it is outside the main experiment matrix.

A cohort is a set of runs on one GPU model that are compared only with each
other. The budget is 120 seconds of wall-clock time, so this device completes
a different amount of work per attempt than the A6000. Nothing here is paired
or pooled with an A6000 result, and the A6000 search stays queued as its own
cohort.

## What carries over unchanged

- **Source and scorer.** The published-schedule pin
  `728a8e33751431cac860ed8776a218d0c0443ffd`, its runtime locks, the pinned
  AppWorld evaluator run offline after all attempts of a run.
- **Benchmark.** The 87 train tasks at seed 17 with the prompt, sampling,
  120-second shared budget, two attempts, 16,384-token context and 24 GiB
  total-VRAM cap of the A6000 search:
  [`a100/cap-search/base.json`](../../../configs/qwen9b/a100/cap-search/base.json)
  differs from the A6000 benchmark only in the device name.
- **Metric.** Oracle success within the budget, as a percentage of the 87
  cells, with the same secondary measures.
- **The cap.** An `entry_budget` of 1,024 entries. The budget rule was fixed
  before the A6000 calibration and applied to it once (only 1,024 entries put
  the baseline at least 10 points below full cache), and the contributor
  confirmed that choice on December 6. The rule is not applied again here:
  this is the same search on another device, not a new choice of budget.
- **Search rules.** One configuration is edited between runs, within the
  same open dimensions: selector among AgentKV, R-KV and StreamingLLM;
  schedule among `chunk`, `first_turn` and `turn`; recovery policy with its
  thresholds; the text reminder; the attempt limit from 1 to 4. A policy is
  kept only if it beats the best kept one by more than the noise floor. A
  difference within twice the floor is settled by running both at seeds 29
  and 31 and comparing three-seed means. At most 15 logged runs.

## What is measured again on this device

- **Qualification.** The A6000 qualification was repeated with only the
  device name changed: 127 in-process live checks with none skipped, the
  process-interruption check and the four-cell dev smoke, executed, scored
  and analyzed, all passed on December 6
  ([compact evidence](validation/a100-cap24.json)). Top-10 overlap with the
  numerical reference was 0.9 here and 1.0 on the A6000; the logit cosine was
  0.9993 on both.
- **Baseline.** AgentKV with the budget held every turn, no rebuild and two
  attempts, at seed 17.
- **Noise floor.** The same baseline at seeds
  [29](../../../configs/qwen9b/a100/cap-search/baseline-seed29.json) and
  [31](../../../configs/qwen9b/a100/cap-search/baseline-seed31.json). The
  sample standard deviation of the three single-seed values is the floor. On
  the A6000 this baseline solved 2 of 87 cells at seed 17, so the floor may
  be small and a few cells may decide a comparison; the three-seed rule above
  is the protection against that.
- **Full cache** is not needed by the keep rule. It runs once at seed 17 only
  if a policy is kept, to state the kept policy as a share of full cache.

## Order of runs

The baseline at seeds 17, 29 and 31 runs first. The first round then tries
six single changes to the baseline, in this fixed order, each at seed 17:

1. [StreamingLLM as the selector](../../../configs/qwen9b/a100/cap-search/round1-1-streamingllm.json).
2. [R-KV as the selector](../../../configs/qwen9b/a100/cap-search/round1-2-rkv.json).
3. [A rebuild triggered by the protocol-failure markers](../../../configs/qwen9b/a100/cap-search/round1-3-symptom.json).
4. [The text reminder](../../../configs/qwen9b/a100/cap-search/round1-4-reminder.json).
5. [Four attempts instead of two](../../../configs/qwen9b/a100/cap-search/round1-5-four-attempts.json).
6. [The first turn deferred and later turns trimmed per chunk](../../../configs/qwen9b/a100/cap-search/round1-6-first-turn.json).

The six run back to back after the baseline, without waiting for one
another's outcome, because each is compared with the baseline's kept value in
this order and none depends on another.

The order is fixed now so that no outcome chooses it. Later rounds refine
whichever policy is kept. If nothing is kept after the first round, the
search stops there and reports that.

## Checks on every run

Every cell present and scored; the committed selection checks
(`scripts/check_schedule_smoke.py`) with zero violations; the budget and
schedule recorded on every attempt; no entries-held profile error. One worker
runs at a time on the machine's own disk, so there is no live I/O guard. The
A6000 guard's rule is applied afterwards instead: a run is void if any ten
consecutive completed cells have a median reset above 5 seconds or a median
trajectory save or tool time above 8 seconds. The machine is a spot
allocation: an interrupted part resumes with its budget charges kept, and its
log entry says so.

## Budget and stopping

The search may use about 27 machine-hours on this device (about $70 of cloud
credit at the December 6 list price), baseline included. One evaluation of 87
cells is about 2 hours. It stops at the first of: 15 logged runs, that
budget, or a first round with nothing kept. Credit that remains goes to a
replication of the eviction-schedule study on this device, which is declared
in its own record before it runs.

## What it can support

- Outcomes on the 87 tasks select a policy. They are not results, and the
  selected policy is in-sample on them.
- A kept policy is confirmed once on the 57 dev tasks, against the baseline
  at the same budget and, as the contributor declared on December 6, also at
  2,048 entries. Those comparisons are declared in their own record first.
- At 1,024 entries the baseline is close to non-functional, so a policy kept
  here mostly shows how to keep the agent working under an extreme cap.
- One model, one benchmark, one device, one budget.

## Amendment before any candidate was scored

Added on December 6, after the seed-17 baseline finished and before the
baseline at seeds 29 and 31 or any candidate run had finished.

The baseline solved 0 of 87 cells at seed 17. If the other two seeds give the
same value, the sample standard deviation is 0 and the keep rule above would
accept a policy that solves a single cell. A measured deviation of zero is
not zero uncertainty, so the floor has a lower bound:

- **Floor.** The larger of the measured standard deviation and one cell
  (100 / 87 = 1.15 points).
- **Consequence when the floor is one cell.** One cell more than the best
  kept value is a discard. Two cells more is within twice the floor and is
  settled at three seeds. Three or more cells more is a keep.

This only makes a keep harder. Nothing else in the design changes.

One evaluation took 2.3 machine-hours rather than the 2 hours estimated, so
the baseline and first round together are about 20.6 machine-hours of the 27
budgeted.

## Status

First round finished on December 7 at 20:56 UTC. The queue started on
December 7 at 00:09 UTC.

Baseline: 0, 1 and 2 of 87 cells at seeds 17, 29 and 31, with the checks
clean on all three. The sample standard deviation of the three values is 1.15
points, which equals one cell, so the floor is one cell and the consequence
stated in the amendment applies. The best kept value is the baseline at seed
17, 0 of 87. Recorded on December 7 at 06:50 UTC, before any candidate run
had finished.

First round, each at seed 17 and judged in the declared order against the
best kept value:

| Candidate | Cells solved of 87 | Decision |
| --- | --- | --- |
| StreamingLLM as the selector | 0 | Discarded |
| R-KV as the selector | 0 | Discarded |
| Rebuild triggered by the protocol-failure markers | 4 | Kept |
| Text reminder | 4 | Discarded, equal to the kept value |
| Four attempts instead of two | 2 | Discarded |
| First turn deferred | 1 | Discarded |

The checks were clean on every run and none was interrupted.

The kept policy is AgentKV with one rebuild triggered by the
protocol-failure markers. Its four solved cells were all first attempts, and
its peak cache was 222 MiB at the median against 117 MiB for the baseline.
The text reminder solved as many cells with no rebuild and the baseline's
peak cache, one on a first attempt and three on a second. One seed does not
separate the two, so this round does not show that the kept policy's gain
comes from the recovered cache. Four attempts fit the 120-second budget in 30
of 87 cells, and both of its solved cells were third attempts. Every cell
solved by any candidate belongs to one of three task families. Each value is
from one seed and within four cells of a baseline that solved 0 to 2 across
its seeds.

No second round is planned. The first round and the baseline used about 20.5
of the 27 machine-hours. The kept policy's dev confirmation at 1,024 entries
ran and is [unresolved](a100-cap-confirmation.md). Its run at 2,048 entries,
the full-cache reference at seed 17
([configuration](../../../configs/qwen9b/a100/cap-search/full-cache-seed17.json))
and the schedule replication are held since December 8 to keep the remaining
credit for the team's L4 runs. None of the three has data.

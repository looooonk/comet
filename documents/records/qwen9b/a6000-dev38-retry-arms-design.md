# Retry curve on the 38 confirmation tasks: the missing arms, on a rented RTX A6000

Declared on December 8, 2026, before any cell of this study exists. One
contributor authorized it and the team has not reviewed it. Exploratory dev
work outside the main experiment matrix. It does not open the test split.

## Why

The project asks whether, under a fixed budget, it is better to rebuild a
compressed cache or to keep it compressed and spend the budget on more
attempts. The [retry curve](a6000-dev19-retry.md) compared the two on the 19
first tasks with eight independent attempts per task and arm. At equal
occupied KV, one rebuilt attempt against the best of two never-rebuild
attempts gave +4.1 points for the fixed trigger [-5.4, 14.1] and +4.8 for
the dynamic trigger [-2.1, 12.8]; two against four gave +7.9 [-4.3, 21.8]
and +9.4 [-1.1, 21.6]. Every interval includes zero. Nineteen tasks cannot
settle a difference of this size.

The 38 confirmation tasks have only part of that comparison. The
[confirmation](a6000-dev38-recovery.md) gives first attempts of all four
arms at seeds 17, 29 and 31, and the [retry-mix study](a6000-dev38-retry-mix.md)
gives single attempts of full cache and of the dynamic rebuild at seeds 37
to 53. The never-rebuild and fixed-rebuild arms have no attempts at those
five seeds, so the comparison cannot be made on these tasks.

## Setup

- **Source.** The pin `9033d070789af6cfa4bcdefd8c3f4d5aee0b3794`, the source
  of the retry-mix study.
- **Tasks.** The 38 dev tasks of the confirmation.
- **Settings.** Those of the retry-mix study, unchanged: Qwen3.5-9B, the v4
  prompt, sampling, the 24 GiB cap, the 16,384-token context and the recovery
  thresholds. Each cell is one attempt from the task's initial state with
  its own 120-second budget.
- **Scoring.** The pinned AppWorld evaluator, offline, after all attempts of
  the run.

| Arm | Seeds | Cells | Attempts at these seeds elsewhere |
| --- | --- | ---: | --- |
| Full cache | 37, 41, 43, 47, 53 | 190 | Retry-mix study, cluster nodes |
| AgentKV 50%, never rebuild | 37, 41, 43, 47, 53 | 190 | None |
| AgentKV 50%, fixed rebuild | 37, 41, 43, 47, 53 | 190 | None |
| AgentKV 50%, dynamic rebuild | 37, 41, 43, 47, 53 | 190 | Retry-mix study, cluster nodes |

[Configuration](../../../configs/qwen9b/a6000/dev38-retry-rented-v1.json):
760 cells in one run, executed arm by arm in the order of the table.
Its digest at the pin is
`b66834714569ea232bb46999c3f4523b48b86276bc267e9dbccc0ab03b452388`.

## A different machine of the same GPU model

The cohort's attempts so far ran on the cluster's RTX A6000 nodes. The
cluster is in its December 8 to 10 maintenance window and its A6000 queue
was backed up by about a week before it. This study runs on one rented
single-GPU RTX A6000 host with the same pinned runtime lock. The GPU model
and the cap are those of the cohort; the machine, its CPU and its driver are
not. The budget is wall-clock time, so that matters.

For that reason the study runs all four arms on the rented host, not only
the two missing ones. Every comparison declared below uses, for a given
task, attempts from one machine type only. The two repeated arms measure
the host difference directly.

The host is qualified before any study cell with the cohort's qualification
script, smoke run and interruption check at the 24 GiB cap. Its evidence is
added to the validation records with the results.

## Declared comparisons

Differences are in oracle success of the best of k independent attempts,
averaged over every choice of k distinct seeds, in percentage points, paired
by task. The 19 first tasks use the eight attempts of the
[retry curve](a6000-dev19-retry.md), all from cluster nodes. The 38 tasks
use the five seeds of this study, all from the rented host. Together they
are the 57 dev tasks in 19 families.

| | Comparison at equal occupied KV | Expectation |
| --- | --- | --- |
| R1 | One fixed-rebuild attempt minus the best of two never-rebuild attempts | Positive |
| R2 | Best of two fixed-rebuild attempts minus the best of four never-rebuild attempts | Positive |
| R3 | One dynamic-rebuild attempt minus the best of two never-rebuild attempts | Positive |
| R4 | Best of two dynamic-rebuild attempts minus the best of four never-rebuild attempts | Positive |

Two attempts at 50% retention are counted as one full-cache attempt and a
rebuilt attempt at its full-size peak, as in the retry curve. That counting
is generous to retrying.

- **Intervals.** The paired task bootstrap and a 95% interval that resamples
  whole task families, 10,000 draws each.
- **Support.** Both intervals exclude zero in the expected direction and the
  Holm-adjusted family p-value across R1 to R4 is below 0.05. An interval
  that includes zero is unresolved, not equivalence.
- **Script.**
  [`scripts/report_retry_arms.py`](../../../scripts/report_retry_arms.py),
  committed while the run was executing and before any score of it existed.
  Run end to end on stand-in exports, it reproduces the best-of-k values and
  the four differences of the retry curve on the 19 tasks.

Expected size, recorded so it cannot be adjusted afterward. On the 19 tasks
the four differences were +4.1, +7.9, +4.8 and +9.4 with interval half-widths
of 7 to 13 points. With three times the tasks the half-widths should fall to
roughly 4 to 8 points. A difference near +8 would then be close to the
boundary and a difference near +4 would stay unresolved. On the 38 tasks the
first attempts at seeds 17, 29 and 31 passed 12 of 114 for never rebuild, 24
for the fixed rebuild, 23 for the dynamic rebuild and 35 for full cache.

Reported descriptively, without a criterion:

- **Host comparison.** For the full-cache and dynamic arms at the same
  seeds, rented host against cluster nodes: passing attempts of 190, the
  paired difference with its task interval, cells whose outcome differs,
  mean seconds per attempt and median decode tokens per second.
- **Four against eight.** The tier of four rebuilt against eight
  never-rebuild attempts needs eight attempts per arm. On the 38 tasks that
  mixes three cluster attempts with five rented ones in every arm. It is
  reported for the 19 tasks alone and for the 57 with that mix stated, and
  read beside the host comparison.
- **Curves and costs.** Best of k for every arm; never rebuild and both
  rebuilt arms against full cache; the self-report selector; mean seconds
  per attempt, attempt-seconds per passing attempt and peak KV.
- **Subsets.** R1 to R4 on the 19 and the 38 tasks separately.

## Checks on the run

Every cell present and scored; attempt statuses and failure reasons; peak
total VRAM under the cap; the charged reset, tool and save times of the
cohort's records. An interrupted cell keeps its recorded attempt and is not
replaced.

## Known in advance

- One rented host, a different machine from the cluster nodes. No attempt of
  this study is pooled with a cluster attempt of the same task in a declared
  comparison.
- The 38 tasks are variants of the 19 task families.
- Five attempts per arm on the 38 tasks, eight on the 19.
- Oracle selection assumes the passing attempt can be picked. It favours
  retrying.
- Attempts are independent, each with its own 120 seconds. Nothing here
  measures attempts that share one budget.
- One model, one benchmark, one retention level.

## Cost

About 11 GPU-hours and about $7 of rental, a planning amount and not a
billed charge.

## Status

The rented host passed qualification on December 8, 2026 and the run started
the same day. It finished on December 9 as one launch with all 760 cells
scored, and the declared analysis is [reported](a6000-dev38-retry-arms.md).
None of R1 to R4 is supported: the four differences are +2.1, +4.9, +0.9 and
+3.7 points and every interval includes zero.

Corrected after the run started: this record first said the four arms of a
task execute next to each other. The runner executes arm by arm. No declared
comparison depends on the order.

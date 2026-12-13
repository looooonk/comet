# Retries that differ: mixing cache configurations across attempts

Declared on November 16, 2026, before any cell of the two studies below
exists. One contributor authorized it and the team has not reviewed it.
Everything here is exploratory train/dev work outside the main experiment
matrix. No test-split run is authorized.

## Why

The project asks whether, under a fixed budget, it is better to rebuild a
compressed cache or to keep it compressed and spend the budget on more
attempts. The [retry curve](a6000-dev19-retry.md) answered one form of that
on the 19 first tasks with eight independent attempts per task and arm:
never-rebuild retries do not catch up. It also showed that full-cache retries
level off. One full-cache attempt solves 27.6% of the tasks and the best of
eight 42.1%, with 11 of 19 tasks never solved. AgentKV at 50% with the
dynamic rebuild goes from 25.7% to 52.6%, with 9 never solved.

That suggests a different use of a compressed configuration: as a second kind
of attempt that fails on different tasks. An undeclared reading of the same
attempts gave 46.9% for two full-cache and two rebuilt attempts against 38.9%
for four full-cache attempts, with an interval that includes zero.

Papers read at abstract level report that retries of one model are strongly
correlated (arXiv 2607.02808) and that mixing models raises coverage (arXiv
2506.12928, 2510.02250). None found uses cache compression as the source of
the difference.

Two rival explanations are tested beside the hypothesis. Any change that
makes attempts differ could do the same, so a full-cache arm at a higher
sampling temperature is run. And a mix could gain only because the rebuilt
arm's own retry curve is steeper, so the mix is compared with rebuilt
attempts alone.

## Declared studies

| Study | Tasks | Conditions | Cells |
| --- | --- | --- | ---: |
| [Retry curve, new tasks](../../../configs/qwen9b/a6000/dev38-retry-v1.json) | The 38 tasks of the cohort's confirmation | Single attempts of full cache and of AgentKV 50% with the dynamic rebuild, at seeds 37, 41, 43, 47 and 53 | 380 |
| [Temperature control](../../../configs/qwen9b/a6000/dev38-retry-hot-v1.json) | The same 38 tasks | Single full-cache attempts at sampling temperature 1.0 instead of 0.7, at seeds 59, 61, 67 and 71 | 152 |

Every other setting is that of the [confirmation](a6000-dev38-recovery.md):
Qwen3.5-9B, the v4 prompt, `top_p` 0.8, the 120-second budget, the 24 GiB cap
and the recovery thresholds. The first study extends two conditions of the
19-task retry study to the new tasks, unchanged. Each cell is one attempt
from the task's initial state with its own 120-second budget.

An attempt's sampling seed depends only on the cell seed and the attempt
index, so attempts of two arms at one seed share their sampling stream. The
temperature control therefore uses seeds no other study of the cohort uses,
and every portfolio below gives each of its attempts a distinct seed.

Neither study needs new code. Both run from the source pin of the
[eviction-schedule studies](a6000-schedule-design.md), which contains these
configurations, and that pin's smoke run checks that an unchanged arm
reproduces the reference study's token stream. The temperature control
changes a sampling setting, so its arm is a separate experiment and is never
pooled with a cohort arm as the same condition.

## Hypotheses and analysis

A portfolio is a set of single attempts at one task. Its success is oracle:
at least one attempt passes. This assumes the passing attempt can be picked,
which no deployed agent can do, so every number is an upper bound.

- **Best of a mix.** For given numbers of attempts per arm, success is
  averaged exactly over every assignment of distinct seeds.
- **Within a shared budget.** Attempts run one after another in a stated
  order of arms, at most four, each charged its recorded seconds. The first
  attempt that does not fit in what is left of the budget fails and ends the
  portfolio, as a timeout does. Seed orders are sampled, 2,000 per task.

All differences are in oracle success over the 38 new tasks and use only the
cells of the two studies above, none of which existed when this was recorded.

| | Comparison | Expectation |
| --- | --- | --- |
| F1 | Best of two full-cache and two rebuilt attempts, minus best of four full-cache attempts | Positive |
| F2 | Within 120 seconds: full cache and rebuilt alternating, full cache first, minus full cache only | Positive |
| F3 | Best of two full-cache and two rebuilt attempts, minus best of two full-cache and two hotter full-cache attempts | None declared |
| F4 | Best of two full-cache and two hotter full-cache attempts, minus best of four full-cache attempts | None declared |
| F5 | Best of two full-cache and two rebuilt attempts, minus best of four rebuilt attempts | None declared |
| F6 | Best of four rebuilt attempts, minus best of four full-cache attempts | None declared |

F1 and F2 test the mix at an equal number of attempts and at the contract's
budget. F3 and F4 separate what compression adds from what any added
variation adds: if F4 is supported and F3 is not, a hotter sampler does as
well and compression has no special role. F5 and F6 separate mixing from the
rebuilt arm's own curve: if F6 is supported and F5 is not, the gain belongs
to rebuilt attempts and not to mixing them with full-cache ones.

Each comparison is reported with the paired task bootstrap and with a 95%
interval that resamples whole task families, 10,000 draws each, unadjusted
and with a Holm adjustment across F1 to F6. A comparison counts as supported
only when both intervals exclude zero, and for F1 and F2 only in the
expected direction. An interval that includes zero is unresolved, not
equivalence. The analysis is
[`scripts/report_retry_mix.py`](../../../scripts/report_retry_mix.py) over
`comet.portfolio` and `comet.declared`, committed with this record and run
end to end on the 19-task exports with stand-in arms.

Reported descriptively, without a criterion:

- Best-of-k curves for full cache and rebuilt attempts on the new seeds, and
  the hotter arm's single-attempt and best-of-k success.
- With the first attempts of the confirmation at seeds 17, 29 and 31, eight
  attempts per task and arm: best-of-k curves, mixes of one, two and four
  attempts per arm, and budgets of 120, 240 and 480 seconds with at most
  eight attempts, on the 38, the 19 and the 57 tasks. A budget above 120
  seconds composes attempts that were each still capped at 120 seconds.
- Both alternating orders and each arm alone, within each budget.
- Per arm: attempts, passing attempts, mean seconds per attempt, tasks
  solved at least once and tasks solved every time.

Expected size, recorded so it cannot be adjusted afterward. The same
statistics on the five retry seeds of the 19 first tasks, where the
hypothesis was formed, are in-sample:

| | Left | Right | Difference | Task interval |
| --- | ---: | ---: | ---: | --- |
| F1 | 48.1% | 41.1% | +7.0 | [-3.0, 20.2] |
| F2 | 37.5% | 34.3% | +3.1 | [-2.0, 9.7] |
| F5 | 48.1% | 48.4% | -0.4 | [-4.9, 3.7] |
| F6 | 48.4% | 41.1% | +7.4 | [-5.3, 24.2] |

Twice the tasks narrow the task interval by at most about a third, and the
family interval by less, because the new tasks are two variants of each
family. An F1 near 7 points and an F2 near 3 would therefore probably stay
unresolved; F1 would need to be well above 10 points. In-sample, the mix
does no better than four rebuilt attempts, so the more likely finding is
about the rebuilt arm's retry curve and not about mixing.

## Known in advance

- Portfolios are composed offline from independent attempts. No cell of
  either study varies its configuration between attempts. Doing that in the
  runner would change a shared interface and needs a team decision.
- Oracle success needs a selector to be realized. In an undeclared reading
  of the 57 tasks, 96 of 171 full-cache first attempts ended as completed
  and wrong, so a gain here is a gain in coverage, not in delivered success.
- One temperature is one design among many. An unresolved F4 does not show
  that no sampling change helps.
- The first three seeds of the 38 tasks were already reported, and an
  undeclared count of tasks solved by any arm used them. They enter only the
  descriptive eight-seed curves.
- The 38 tasks are variants of the 19 task families.
- A rebuilt attempt takes about a third longer than a full-cache attempt, so
  equal attempt counts are not equal budgets. F2 is the budget-matched form.
- One model, one benchmark, one compressed configuration, one device.

## Status

Declared on November 16, 2026. The two studies ran on November 26 and 27,
2026 from source `9033d07`, the pin of the eviction-schedule studies,
without a guard trip, and the declared analysis is
[reported](a6000-dev38-retry-mix.md). None of F1 to F6 is supported. F1 and
F2, which expected the mix to gain, are -1.1 and -1.0 points and unresolved.

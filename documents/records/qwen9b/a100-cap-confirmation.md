# Qwen3.5-9B on the A100 80GB: dev confirmation of the policy kept under a 1,024-entry cap

The first of the two declared runs finished. K1 is unresolved, and K2 did not
run. One contributor authorized this and the team has not reviewed it.
Exploratory dev work on one seed.

- At 1,024 entries the kept policy, one rebuild triggered by the
  protocol-failure markers, solved 4 of 57 dev tasks and the baseline solved
  2: +3.5 points, task interval [-3.5, 10.5], family interval [0.0, 10.5].
  The Holm-adjusted p-value is 1.0. K1 is unresolved, so the search's
  selection is unconfirmed. That is not evidence that the rebuild adds
  nothing.
- First-attempt success is equal, 2 of 57 in each arm. Three tasks gain and
  one loses. Every solved cell is in one of two task families.
- The kept policy rebuilt in 99 of 105 attempts. Its median peak cache was
  213.5 MiB against 116.9 MiB, and its attempts were longer.
- K2, the same comparison at 2,048 entries, has no data. The Holm adjustment
  counts it as declared.

[Compact evidence](a100-cap-confirmation.json) |
[Declared design](a100-cap-confirmation-design.md) |
[Memory-cap search](a100-cap-search-design.md)

## Outcomes

The [configuration](../../../configs/qwen9b/a100/cap-confirmation/b1024-seed17.json)
ran unchanged: two AgentKV conditions that hold 1,024 entries every turn, on
the 57 dev tasks at seed 17, 114 cells.

| Arm | Oracle of 57 | First attempt of 57 | Attempts | Passing attempts | Attempts rebuilt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline, no rebuild | 2 | 2 | 107 | 4 | 0 |
| Kept policy, rebuild on the protocol-failure markers | 4 | 2 | 105 | 4 | 99 |

| Arm | Completed | Error | Timeout | Context limit | Mean attempt seconds | Decode tokens per second | Peak cache MiB, median (max) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 10 | 69 | 18 | 10 | 45.2 | 15.9 | 116.9 (162.9) |
| Kept policy | 13 | 53 | 30 | 9 | 56.2 | 14.9 | 213.5 (432.8) |

The baseline solved `6bdbc26_2` and `6bdbc26_3`, each on both attempts. The
kept policy solved `6bdbc26_1` and `6bdbc26_3` on the second attempt and
`b119b1f_1` and `b119b1f_2` on the first. Rebuilds took 508 seconds in
total, about 5 seconds each.

## The declared comparisons

Differences are in oracle success, in percentage points, paired by task at
seed 17, with the paired task bootstrap and the family interval (10,000
draws). The script was committed with the design before the run and ran
unchanged.

| | Comparison | Difference | Task interval | Family interval | Family p | Holm p | Supported |
| --- | --- | ---: | --- | --- | ---: | ---: | --- |
| K1 | Kept policy minus baseline at 1,024 entries | +3.5 | [-3.5, 10.5] | [0.0, 10.5] | 0.70 | 1.0 | No |
| K2 | Kept policy minus baseline at 2,048 entries | No data | | | | 1.0 | No |

Descriptive, without a criterion. On first-attempt success K1's difference
is 0.0 points, family interval [-10.5, 10.5]. On the 19 first tasks the arms
solve 2 and 1 of 19, and on the 38 new tasks 2 and 1 of 38. The gain at
1,024 entries minus the gain at 2,048 is unavailable.

The design expected this outcome: a difference of two or three tasks stays
unresolved under this criterion.

## Execution

- Run `a100-cap-11-confirm-b1024-s17`, December 7 at 21:01 UTC to December 8
  at 00:08 UTC, 3.09 worker-hours. The baseline arm ran first.
- Every cell is present and scored. The selection checks found 0 violations
  in 212 attempts. The post-hoc I/O rule did not trip: the worst ten-cell
  medians were 1.9 seconds for a reset, 0.3 for a trajectory save and 0.8
  for a tool call. No interruption and no resume.
- K2's run was queued behind this one and started on December 8 at 00:08:48
  UTC, eight seconds before a hold reached the machine. It was stopped at
  00:10:16 UTC during the first attempt of its first cell. No cell finished
  and nothing was scored. Its run folder was moved aside and is not used, so
  a later run of K2 starts every cell from the initial state.
- The contributor held K2, the search's full-cache reference and the
  schedule replication on December 8 to keep the remaining cloud credit for
  the team's L4 runs. None of the three has data.

## Limits

- One seed and a difference of two tasks. The solved cells are in two of the
  19 task families.
- The arms are compared at equal entries held between rebuilds, not at equal
  peak cache: the kept policy's peak is about twice the baseline's.
- There is no text-reminder arm, so a gain here could not be attributed to
  the recovered cache. On the train tasks the reminder solved as many cells
  as the rebuild.
- The policy was selected at this budget on train tasks at one seed, where
  it was within four cells of a baseline that solved 0 to 2 across seeds.
- One model, one benchmark, one device.

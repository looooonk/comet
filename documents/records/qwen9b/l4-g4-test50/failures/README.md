# When does recovery have a chance to help?

**At 25% retention, tool failures appear early and the dynamic trigger rarely fires.**
At 50%, the first failed call typically comes later, leaving more opportunities to
test the timing of a rebuild. These results use the [nine scored L4 runs](../README.md)
from December 12, 2026. All three policies use the same 50 tasks and three seeds.

![First-attempt outcomes by AgentKV retention and recovery policy](first-attempt-outcomes.png)

[Slide-ready PDF](first-attempt-outcomes.pdf) · [Group summaries](summary.csv) · [Attempt data](attempts.csv)

## Failure analysis

Each retention level includes 450 first attempts across the three policies.
A protocol stop occurs after four consecutive execution or action failures.
A failed tool call is an individual event. An agent can recover from one and
still solve the task. The two counts can overlap.

| KV retained | Protocol stops | Timeouts | Context limit | Saved trajectories with a tool error | Median first failed call among those with errors |
|---|---:|---:|---:|---:|---:|
| 75% | 8 | 140 | 32 | 282/448 | 6 |
| 50% | 8 | 160 | 127 | 330/448 | 4 |
| 25% | 220 | 185 | 9 | 377/444 | 1 |

At 25%, **323 of 444** saved first attempts failed on their first tool call.
A policy that rebuilds after call one can only affect what happens next.
At 50%, timeouts and context limits together ended 287/450 first attempts.

| KV retained | Fixed @ 4 triggered | Dynamic triggered | Fixed recorded seconds per cell | Dynamic recorded seconds per cell |
|---|---:|---:|---:|---:|
| 75% | 148/150 | 146/150 | 9.58 | 9.94 |
| 50% | 138/150 | 142/150 | 11.09 | 11.84 |
| 25% | 52/150 | 13/150 | 1.65 | 0.64 |

Trigger counts use recorded first-attempt requests. At 25%, 106 of the 137
dynamic first attempts with no recorded trigger reached three calls but never
reached 6,144 raw context tokens at a decision point. The context threshold
therefore blocked many opportunities. Whether an earlier rebuild would have
helped remains an experimental question.

Seconds per cell sum recorded admission and rebuild durations across both
attempts, then divide by 150, including cells with no rebuild. Some requests
lack timing information. See the request and timing coverage columns in the CSV.
The main study retains all interruptions and reports success across both attempts.

## Timing diagnostic at 50% retention

We applied each trigger rule to the decision points recorded under **never**
on 137 uninterrupted first attempts with saved trajectories. Of these, 102
had a failed tool call. A trigger after call k can precede an error on call
k+1, but it is already too late to precede an error on call k.

| Rule | Threshold reached out of 137 | Eligible before the first failed call out of 102 |
|---|---:|---:|
| Never | 0 | 0 |
| Fixed @ 1 | 137 | 75 |
| Fixed @ 2 | 134 | 64 |
| Fixed @ 3 | 129 | 56 |
| Fixed @ 4 | 127 | 41 |
| Dynamic | 129 | 39 |

Fixed @ 2 had 23 more opportunities than Fixed @ 4 to act before a first error.
The [diagnostic](timing-opportunities.csv) measures opportunities on unchanged
trajectories. Only a fresh run can measure outcomes after a different intervention.

## Paired timing pilot on Insomnia

The planned dev pilot uses the same six policies, AgentKV at 50% retention,
Qwen3.5-9B, seed 17, the existing 19 dev families, a 24 GiB total VRAM cap,
and 120 seconds shared by up to two attempts. These are 114 fresh-start cells.
Each of three disjoint task blocks runs every policy on a single RTX A6000
allocation. The order rotates across blocks. Different blocks may use different
hosts. This exploratory pilot stays separate from the L4 test results.

The [Slurm array](../../../../../infra/slurm/agentkv_timing.sh) uses the
[configuration generator](../../../../../scripts/agentkv_timing.py). Supply the
site's A6000 selection, an absolute COMET_STUDY_RUN directory, COMET_EXPECTED_COMMIT
and the usual hybrid runtime variables. After all blocks are scored, run
`python scripts/agentkv_timing.py "$COMET_STUDY_RUN"` to produce timing.csv.
The summary requires all task pairs and matching configuration digests.

## Reproduce the offline analysis

Use the managed CPU environment and the nine archives listed in the
[artifact inventory](../artifacts.csv). Use a fresh output directory.

```sh
python scripts/analyze_g4_failures.py "$G4_ARCHIVE_DIR" "$NEW_OUTPUT"
python scripts/plot_g4_failures.py "$NEW_OUTPUT"
```

The plotting step uses Matplotlib 3.10.8. The audit covers 2,167 attempts,
including 2,151 with saved trajectories. Missing trajectories have blank event
fields. The analysis counts one call per executed action, including execution
failures. Invalid actions do not advance the call index. The first failed call
uses the recorded “Execution failed” marker. First error turn also counts
invalid actions, following the repository trajectory audit. Terminal outcomes
come from the saved evaluator scores. No tool inputs or responses are exported.

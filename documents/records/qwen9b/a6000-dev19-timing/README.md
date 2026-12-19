# When should AgentKV rebuild the cache at 50% retention?

**Rebuilding after the first or second tool call gave the highest oracle success
in this dev pilot.** Fixed@1 solved 9 of 19 tasks within budget and Fixed@2
solved 8. Fixed@4 and Dynamic each solved 5. The first three fixed triggers
tied on first-attempt success, so retries account for the difference in their
aggregate scores.

## Results

Each row covers the same 19 AppWorld dev tasks. Oracle success counts a task if
either of up to two sequential attempts succeeded within a shared 120-second
budget. It assumes perfect selection and gives an upper bound. The last column
counts tasks gained and lost against Never under that metric.

| Policy | First attempt | Oracle within budget | Oracle gains / losses vs Never |
| --- | ---: | ---: | ---: |
| Never | 2/19 (10.5%) | 3/19 (15.8%) | — |
| Fixed@1 | 6/19 (31.6%) | **9/19 (47.4%)** | 7 / 1 |
| Fixed@2 | 6/19 (31.6%) | 8/19 (42.1%) | 5 / 0 |
| Fixed@3 | 6/19 (31.6%) | 6/19 (31.6%) | 4 / 1 |
| Fixed@4 | 4/19 (21.1%) | 5/19 (26.3%) | 3 / 1 |
| Dynamic | 5/19 (26.3%) | 5/19 (26.3%) | 3 / 1 |

**Which tasks changed?** Fixed@1 kept all five oracle successes from Fixed@4
and added four. Fixed@2 kept those five and added three. Comparing Fixed@1
directly with Fixed@2, three tasks favored Fixed@1 and two favored Fixed@2.
The net difference was one task (+5.3 percentage points, paired 95% bootstrap
interval −15.8 to +26.3). The pilot leaves the choice between them open.

The [earlier L4 failure analysis](../l4-g4-test50/failures/README.md) suggested
that an earlier rebuild could precede more tool errors. This experiment varied
the trigger on fresh runs. The scores alone cannot establish whether a rebuild
prevented a specific error. These 19 dev families and one seed support following
up on early recovery with more seeds and independent tasks. Keep this pilot
separate from held-out L4 results.

## Design and evidence

On December 13, 2026, Qwen3.5-9B ran on Insomnia with AgentKV at 50% retention,
seed 17, a 16,384-token context limit and a 24 GiB peak total VRAM cap. Never
disabled recovery. Fixed@k requested a rebuild after k tool calls. Dynamic
required both at least three calls and at least 6,144 context tokens. An
admitted rebuild re-prefilled the raw transcript and reapplied retention at
most once per attempt.

Three disjoint blocks of 7, 6 and 6 tasks each ran all six policies on one
RTX A6000 per block. Hosts differed across blocks and policy order rotated.
All 114 cells were scored across 223 attempts with zero interruptions.
Timeouts and other unsuccessful attempts remain in the results.

| File | Contents |
| --- | --- |
| [timing.csv](timing.csv) | Six policy totals from the timing runner |
| [cells.csv](cells.csv) | Paired outcomes and attempt counts for all 114 cells |
| [paired-differences.csv](paired-differences.csv) | First-attempt and oracle gains, losses, ties and differences in percentage points |
| [block-metrics.csv](block-metrics.csv) | Per-block latency, throughput, estimated FLOPs, peak memory and recovery costs from the analyzer |
| [artifacts.csv](artifacts.csv) | Policy order, run IDs, digests and SHA-256 hashes for all 18 runs |

The paired intervals resample the 19 sorted task IDs with replacement, keeping
policies together. We used 10,000 draws of 19 IDs via Python
`random.Random(42).choices` and the 250th and 9,750th ordered differences.
These exploratory intervals capture task variation with a fixed seed, with
no adjustment for multiple comparisons. Resource figures use available
observations. Timed requests count the requests with recorded recovery costs.

The [configuration generator and summarizer](../../../../scripts/agentkv_timing.py)
and [Slurm runner](../../../../infra/slurm/agentkv_timing.sh) used revision
`dcd5aaef45eb12ec15b093b53a16b22a4f3dc36b`. See the
[launch instructions](../l4-g4-test50/failures/README.md#paired-timing-pilot-on-insomnia).
To check the summary from the compact export, group the cells by policy, sum
each success column, and pair oracle outcomes with Never by task ID.

# GPU accounting

[Overview](../README.md) · [Results](results.md) · [Reproduction](reproduce.md)

**The main L4 comparison used 176.49 GPU-hours of charged task time** across
5,550 cells, including the full-cache control. Each worker held one GPU and
ran one sequence at a time. The sum across workers can exceed the elapsed
time of a parallel study.

| GPU, one per worker | Charged GPU-hours with timing records |
| --- | ---: |
| NVIDIA L4 | 254.29 |
| NVIDIA RTX PRO 6000 Blackwell Server Edition | 111.84 |
| NVIDIA RTX A6000 | 79.51 |
| **Total for the studies itemized below** | **445.64** |

These totals cover the measured task budgets we can reconstruct. They include
tools, retries, recovery, saving and cleanup, including charged interruptions
and observed overruns. They exclude model loading, separate warm-up, offline
evaluation and idle time. Some studies lack comparable timings. See
[coverage limits](#coverage-limits) before using this total for cost estimates.

## Main L4 experiment

| Group | Selector and retention | Cells | GPU-hours |
| --- | --- | ---: | ---: |
| [1](records/qwen9b/l4-fleet-g1-cells-2026-12-09.csv) | StreamingLLM 50%, 75%, 90% | 1,350 | 44.21 |
| [2](records/qwen9b/l4-g2-test50/cells.csv) | StreamingLLM 25%, R-KV 75%, 90% | 1,350 | 43.72 |
| [3](records/qwen9b/l4-fleet-g3-cells-2026-12-10.csv) | R-KV 25%, 50%, AgentKV 90% | 1,350 | 42.74 |
| [4](records/qwen9b/l4-g4-test50/conditions.csv) | AgentKV 25%, 50%, 75% | 1,350 | 41.39 |
| [Control](records/qwen9b/l4-fleet-full-control-cells-2026-12-09.csv) | Full KV | 150 | 4.42 |
| **Total** | **36 compressed conditions and one control** | **5,550** | **176.49** |

Groups label assignments, not a fixed machine count. Group 2 continued on a
[replacement L4](records/qwen9b/l4-fleet-g2-continuation-2026-12-11.md).
The control shared the Google Cloud host used for Never and Fixed@4 in
[group 3](records/qwen9b/l4-fleet-g3-status-2026-12-08.json). Dynamic in that
group moved to a rented L4. The three AgentKV 50% policies ran together in
group 4. Use those policies for the same-host recovery comparison.

## Other timed studies

| Device | Study and timing source | GPU-hours |
| --- | --- | ---: |
| L4 | Fixed@2, [StreamingLLM on Google Cloud](records/qwen9b/l4-fixed2-gcp-sl-cells-2026-12-09.csv), 600 cells | 19.76 |
| L4 | Fixed@2, [AgentKV on Vast.ai](records/qwen9b/l4-fixed2-vast-akv-cells-2026-12-10.csv), 600 cells | 18.79 |
| L4 | [1,800-second follow-up on Google Cloud](records/qwen9b/uncapped-gcp-cells-2026-12-14.csv), 300 cells | 29.31 |
| L4 | [R-KV 90% pilot](records/qwen9b/l4-pilot-rkv90fixed-cells-2026-12-07.csv), 150 cells | 4.78 |
| L4 | [Earlier studies](../experiments/l4-studies.md), seven single-seed analysis files | 5.17 |
| Blackwell | [Train grid, diagnostic and dev confirmation](../experiments/blackwell-pilots.md) | 3.68 |
| Blackwell | [Compression grid](records/qwen9b/analysis/test50-final-analysis.json) and [corrective replication](records/qwen9b/analysis/test50-cuda-repair-analysis.json) | 49.33 + 8.47 |
| Blackwell | [Dev recovery, seed 17 and seeds 29/31](records/qwen9b/dev19-recovery-summary.json) | 12.84 + 25.27 |
| Blackwell | [Retention frontier](records/qwen9b/dev19-frontier.json) and [trigger timing](records/qwen9b/dev19-trigger-timing.json) | 8.98 + 3.26 |
| RTX A6000 | [Trigger pilot](records/qwen9b/a6000-dev19-timing/block-metrics.csv) and [38-task confirmation](records/qwen9b/a6000-dev38-recovery.json) | 2.92 + 10.65 |
| RTX A6000 | [First 19 controls](records/qwen9b/a6000-dev19-controls.json) and [38 additional variants](records/qwen9b/a6000-dev57-controls.json) | 7.05 + 10.92 |
| RTX A6000 | [80% retention](records/qwen9b/a6000-dev19-retention80.json) and [prompt budget](records/qwen9b/a6000-dev57-prompt-budget.json) | 3.86 + 12.44 |
| RTX A6000 | [Eviction timing](records/qwen9b/a6000-dev57-schedule.json) and [published schedule](records/qwen9b/a6000-dev57-published-schedule.json) | 12.97 + 6.69 |
| RTX A6000 | [Retry curve](records/qwen9b/a6000-dev19-retry.json) and [retry portfolios](records/qwen9b/a6000-dev38-retry-mix.json) | 5.48 + 6.52 |

## How to check the totals

Sum each cell's `elapsed_seconds` once and divide by 3,600. Where only a mean
is available, multiply it by the number of cells it represents. Published means
have limited precision. We round after adding, so displayed rows may differ
from the total by a hundredth of an hour.

Run this from the repository root with Python 3 to verify the main comparison
and the longer-deadline correction.

```bash
python3 - <<'PY'
import csv
from pathlib import Path

root = Path("documents/records/qwen9b")

def read(name):
    with (root / name).open(newline="") as file:
        return list(csv.DictReader(file))

seconds = 0
for name in [
    "l4-fleet-g1-cells-2026-12-09.csv",
    "l4-g2-test50/cells.csv",
    "l4-fleet-g3-cells-2026-12-10.csv",
    "l4-fleet-full-control-cells-2026-12-09.csv",
]:
    seconds += sum(float(row["elapsed_seconds"]) for row in read(name))
for row in read("l4-g4-test50/conditions.csv"):
    seconds += int(row["tasks"]) * float(row["mean_latency_seconds"])
print("Main L4 GPU-hours", round(seconds / 3600, 2))

times = [float(row["elapsed_seconds"]) for row in read("uncapped-gcp-cells-2026-12-14.csv")]
print("Longer deadline GPU-hours", round(sum(times) / 3600, 2))
print("Longest cell in seconds", round(max(times), 2))
PY
```

For the earlier L4 and Blackwell [analysis files](records/qwen9b/analysis/),
multiply each condition's `latency_seconds.value` by its task and seed counts.
The three filenames ending in `-blackwell-analysis.json` and the two
`test50-*-analysis.json` files are Blackwell. The seven remaining
`*-analysis.json` files are L4. Exclude the independent-budget comparison,
which reuses runs. Diagnostic branches each include their preparation charge.

For Blackwell dev studies, weight each `mean_latency_seconds` by 19 tasks
and the seeds in that study. The timing study contributes only the new
thresholds 1, 2, 6 and 8, using `shared_analysis.latency_seconds`.
For RTX A6000 use the new executions under `per_cell_charged_io` and their
cell counts, either `means_all_cells.elapsed_seconds` or `mean_elapsed_seconds`.
For the trigger pilot use the block task counts and mean latencies. Reused
reference arms enter only once.

## Correction to the 1,800-second record

The [original summary](records/qwen9b/uncapped-gcp-results-2026-12-14.json)
reports 44.47 hours and apparent overruns. The [runner](../src/comet/runner.py#L271-L299)
records time since the start of the **cell** after each attempt. Adding those
readings counts the first attempt twice for every retry. Disregard the derived
hours, summed attempt columns, budget means based on those sums and the
overrun claim. The [cell export](records/qwen9b/uncapped-gcp-cells-2026-12-14.csv)
gives **29.31 hours**, with a maximum of **1,179.47 seconds**. All 300 cells
finished within 1,800 seconds. The success counts are unchanged.

## Coverage limits

The total excludes the [Modal R-KV follow-up](records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json),
the [RTX A6000 test mirror](results.md#the-a6000-mirror-cluster-rtx-a6000-50-test-tasks-three-seeds),
studies with only medians or incomplete timings, legacy studies and voided
launches. Multiplying all cells by their deadline would overstate time for
early completions. No complete project-wide billing total is available here.

Separate records give [42.737 rental hours](records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json)
for the L4 AgentKV follow-up, [13.21 rental hours](records/qwen9b/a6000-dev38-retry-arms.json)
for the RTX A6000 retry arms and [3.093 worker-hours](records/qwen9b/a100-cap-confirmation.json)
for the A100 confirmation. These include different overheads. Adding rental
time to cell time would also count some work twice.

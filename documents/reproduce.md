# Reproduce COMET

[Overview](../README.md) · [Results](results.md) · [GPU accounting](compute.md) · [Run map](../experiments/README.md#l4-run-map)

Use Bash from the repository root after cloning. The first check requires
only Python 3. A fresh experiment downloads the model and benchmark. Rescoring
the original attempts requires archived AppWorld environments held separately.

```bash
git clone https://github.com/looooonk/comet.git
cd comet
export COMET_REPO="$PWD"
```

## Check the headline without a GPU

Compute first-attempt and oracle success rates from the task-level exports.
The same 50 tasks occur under each of seeds 17, 29 and 31 in all four rows.

```bash
python3 - <<'PY'
import csv
from pathlib import Path

records = Path("documents/records/qwen9b")
with (records / "l4-g4-test50/cells.csv").open() as file:
    agent = [row for row in csv.DictReader(file) if row["retention_pct"] == "50"]
with (records / "l4-fleet-full-control-cells-2026-12-09.csv").open() as file:
    full = list(csv.DictReader(file))

pairs = {(row["task_id"], row["seed"]) for row in full}
for policy in ["never", "fixed", "dynamic", "full"]:
    rows = full if policy == "full" else [r for r in agent if r["policy"] == policy]
    assert len(rows) == len(pairs) == 150
    assert {(r["task_id"], r["seed"]) for r in rows} == pairs
    first = sum(int(r["first_success"]) for r in rows) / len(rows)
    oracle = sum(int(r["oracle_success"]) for r in rows) / len(rows)
    print(policy, f"{first:.1%}", f"{oracle:.1%}")
PY
```

Expected output, with first-attempt rates followed by oracle rates:

```text
never 10.7% 10.7%
fixed 18.0% 19.3%
dynamic 20.7% 20.7%
full 20.7% 24.0%
```

The [group 4 analysis](records/qwen9b/l4-g4-test50/README.md) gives the
task-bootstrap procedure. The [team grid](records/qwen9b/l4-g2-test50/team-grid.csv)
contains every selector, retention and policy combination by seed.

## Set up one NVIDIA L4

Use Linux x86_64, Python 3.12 with development headers, uv 0.13.0, CUDA 12.x,
a C/C++ compiler and persistent storage. The frozen configurations check for
the exact device name **NVIDIA L4**. The study caps total device memory at
21 GiB. Use a fresh run directory and verify space and inodes before launch.
The [setup script](../scripts/setup_runtime.sh) installs the
[pinned packages](../requirements.txt), local selectors and AppWorld bundles.

```bash
set -euo pipefail
export COMET_REPO="$PWD"
export COMET_STORAGE="$HOME/comet-storage"  # Choose persistent storage on the worker.
export COMET_ENV="$COMET_STORAGE/environments/comet-hybrid"
export COMET_APPWORLD_ROOT="$COMET_STORAGE/appworld"
export COMET_RUNTIME_PROFILE=hybrid
export STUDY="$COMET_STORAGE/runs/l4-reproduction"
export L4="$COMET_REPO/configs/qwen9b/l4"
source scripts/runtime_caches.sh
df -h "$COMET_STORAGE"
df -i "$COMET_STORAGE"
bash scripts/setup_runtime.sh hybrid "$COMET_ENV"
source scripts/activate_runtime.sh hybrid
python -c 'from triton.runtime import driver; print(driver.active.get_current_target())'
comet doctor --gpu
```

Check that Triton reports CUDA and the device is an L4. Then download the
[pinned snapshot](../dependencies.lock.json) and AppWorld data 0.2.0 and
run the [live qualification](validation/README.md). Inspect the check results
including skips before proceeding.

```bash
bash scripts/download_assets.sh "$COMET_ENV" "$COMET_APPWORLD_ROOT" --model-9b-hybrid
export COMET_MODEL_PATH="$HF_HOME/hub/models--Qwen--Qwen3.5-9B/snapshots/c202236235762e1c871ad0ccb60c8ee5ba337b9a"
export COMET_MODEL="$COMET_MODEL_PATH"
export COMET_CHECK_OUTPUT="$STUDY/qualification"
export COMET_RESUME_CONFIG="$COMET_REPO/configs/qwen9b/checks/resume-l4-v2.json"
export COMET_HYBRID_APPWORLD_CONFIG="$L4/baseline-v4.json"
export COMET_GPU_CAP_BYTES=22548578304 COMET_GPU_WORKSPACE_BYTES=2147483648
export COMET_TEST_CONTEXT_TOKENS=16384 COMET_TEST_CAPACITY=1
bash scripts/qualify_hybrid.sh
```

## Rerun AgentKV and full cache

Run these commands in the same shell. The [group 4 launcher](../infra/gcp/run_agentkv_g4.sh)
runs the two-task train pilot, freezes nine prepared configurations, then
executes, scores and analyzes them. This covers AgentKV at 25%, 50% and 75%.
The reference loop runs the three already frozen full-cache units. Together
these used about **46 hours** of task time on one L4, plus setup and scoring.
Timing and interruptions can change success rates even with fixed seeds.

```bash
unset COMET_RESUME COMET_MAX_CELLS COMET_INTEGRATION_SMOKE
bash infra/gcp/run_agentkv_g4.sh "$STUDY/g4"

run_unit() {
    export COMET_CONFIG="$1" COMET_RUN="$2"
    comet validate "$COMET_CONFIG"
    bash scripts/run_experiment.sh
    comet evaluate "$COMET_RUN"
    comet analyze "$COMET_RUN" --output "$COMET_RUN/analysis.json"
}

for seed in 17 29 31; do
    run_unit "$L4/test50-full-control-v1-seed$seed.json" "$STUDY/full-seed$seed"
done
```

Read the fresh scores in the same order as the offline check. The original
control ran on a different host. Running it here keeps the new comparison on
one machine. Keep the new measurements separate from the published rates.

```bash
python - <<'PY'
import json
import os
from pathlib import Path

root = Path(os.environ["STUDY"])
for prefix, policy in [("g4/n4", "never"), ("g4/m4", "fixed"),
                       ("g4/d4", "dynamic"), ("full", "full")]:
    condition = "full_best_of_n" if policy == "full" else f"agentkv_50_{policy}"
    rows = []
    for seed in [17, 29, 31]:
        scores = json.loads((root / f"{prefix}-seed{seed}/scores.json").read_text())
        assert scores["status"] == "completed"
        selected = [r for r in scores["cells"] if r["condition"]["id"] == condition]
        assert len(selected) == 50
        rows.extend(selected)
    first = sum(r["single_attempt_success"] for r in rows) / len(rows)
    oracle = sum(r["oracle_success"] for r in rows) / len(rows)
    print(policy, f"{first:.1%}", f"{oracle:.1%}")
PY
```

## Complete the 36-condition grid

Use the same qualified runtime, `run_unit` function and completed group 4
pilot. Groups 1 and 4 require a freeze step. The files in `prepared/` cannot
be launched directly as final evaluations. Groups 2 and 3 have frozen inputs.
Each unit contains three conditions and 50 tasks for one seed. For example,
`n3-seed17` runs R-KV 50%, R-KV 25% and AgentKV 90% without recovery.

```bash
mkdir -p "$STUDY/frozen"
for group in 1 2 3; do
    for policy in n m d; do
        for seed in 17 29 31; do
            unit="$policy$group-seed$seed"
            name="test50-recovery-mirror-v1-$unit.json"
            config="$L4/$name"
            if [[ "$group" == 1 ]]; then
                config="$STUDY/frozen/$name"
                comet freeze "$L4/prepared/$name" --pilot-run "$STUDY/g4/train-pilot" --output "$config"
            fi
            run_unit "$config" "$STUDY/g$group/$unit"
        done
    done
done
```

Here `n`, `m` and `d` mean Never, Fixed@4 and Dynamic. Compare each
`scores.json` by task ID, condition and seed with its [cell export](../experiments/README.md#l4-run-map).
For a stopped unit, follow the [resume procedure](experiments.md) with the
same frozen input and output path. Never recreate a consumed budget.

## Follow-ups and figures

- [Reconstruct the Fixed@2 and longer-deadline comparisons](followups.md)
  from the measured settings, separately from the main grid.
- [Regenerate the presentation charts](records/qwen9b/figures/presentation/README.md)
  from committed counts with Matplotlib 3.10.8. The report plots in
  [Results](results.md) use the same counts with different formatting.
- For the earlier Blackwell study, the [analysis and plotting guide](../experiments/reproducibility.md#regenerating-the-main-figures)
  explains the inputs. To regenerate its compression plot in a **separate CPU shell**
  from the checkout root, run the following.

```bash
export COMET_REPO="$PWD" COMET_ENV="$PWD/.venv-cpu"
bash scripts/setup_runtime.sh cpu "$COMET_ENV"
uv pip install --python "$COMET_ENV/bin/python" -e '.[plots]'
source scripts/activate_runtime.sh cpu
comet plot-aggressivity documents/records/qwen9b/analysis/test50-final-analysis.json \
    --y-limits 0 50 --output test50-compression.png
```

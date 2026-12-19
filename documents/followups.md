# Reconstruct the L4 follow-ups

[Reproduction guide](reproduce.md) · [Fixed@2 results](results.md#rebuilding-earlier-l4-rebuild-after-2-tool-calls) · [Longer deadline](results.md#raising-the-budget-l4-1800-seconds)

These are separate experiments. The repository contains the recorded conditions,
seeds and outcomes, but lacks the original frozen L4 follow-up files. The recipe
below creates **new inputs** from the published settings. It cannot recover
original run IDs, host interruptions or exact wall-clock behavior.

| Deadline | Selector | Retention | Original platform | Cells |
| --- | --- | --- | --- | ---: |
| 120 s | [StreamingLLM](records/qwen9b/l4-fixed2-gcp-sl-results-2026-12-09.json) | 90%, 75%, 50%, 25% | Google Cloud | 600 |
| 120 s | [R-KV](records/qwen9b/l4-fixed2-modal-rkv-results-2026-12-09.json) | 90%, 75%, 50%, 25% | Modal | 600 |
| 120 s | [AgentKV](records/qwen9b/l4-fixed2-vast-akv-results-2026-12-10.json) | 90%, 75%, 50%, 25% | Vast.ai | 600 |
| 1,800 s | [AgentKV and StreamingLLM](records/qwen9b/uncapped-gcp-cells-2026-12-14.csv) | 50% and 90%, respectively | Google Cloud | 300 |

## Prepare a new comparison

Use the [qualified hybrid shell](reproduce.md#set-up-one-nvidia-l4) and the
`run_unit` function from the main guide. Choose **one** deadline per run.
Both use Fixed@2, seeds 17/29/31 and the same 50 held-out tasks. The following
writes only to a new directory under your run storage. It creates one train
pilot for this deadline and one final input per selector, retention and seed.
The original StreamingLLM short runs grouped four retentions per seed.

```bash
export DEADLINE=120  # Or 1800 for the two longer-budget conditions.
export FOLLOW="$STUDY/fixed2-$DEADLINE"
python - <<'PY'
import json
import os
from pathlib import Path

from comet.config import Experiment

seconds = int(os.environ["DEADLINE"])
if seconds not in (120, 1800):
    raise ValueError("Choose 120 or 1800 seconds")
prepared = Path(os.environ["L4"]) / "prepared"
out = Path(os.environ["FOLLOW"]) / "inputs"
out.mkdir(parents=True, exist_ok=False)

def write_input(name, config):
    config["experiment_id"] = f"l4-fixed2-reproduction-v1-{seconds}-{name}"
    config["notes"] = "Fresh reconstruction of the published L4 Fixed@2 settings."
    config["triggers"]["fixed_tool_calls"] = 2
    config["budget_seconds"] = seconds
    config["frozen"] = None
    Experiment.from_dict(config, allow_unfrozen=True)
    (out / f"{name}.json").write_text(json.dumps(config, indent=2) + "\n")

pilot = Experiment.load(prepared / "test50-pilot-evidence-v1.json")
write_input("train", pilot.to_dict())
for seed in [17, 29, 31]:
    for group in [1, 2, 3, 4]:
        source = prepared / f"test50-recovery-mirror-v1-m{group}-seed{seed}.json"
        study = Experiment.load(source, allow_unfrozen=True)
        for condition in study.conditions:
            if seconds == 1800 and condition.id not in {"agentkv_50_fixed", "streamingllm_90_fixed"}:
                continue
            config = study.to_dict()
            config["conditions"] = [condition.to_dict()]
            write_input(f"{condition.id}-seed{seed}", config)
PY
```

## Execute and score

The freeze step requires a completed train pilot matching the new trigger and
deadline. The pilot uses training tasks only. Keep all timed-out or interrupted
attempts in the results and follow the [resume rules](experiments.md) if needed.

```bash
mkdir "$FOLLOW/frozen"
run_unit "$FOLLOW/inputs/train.json" "$FOLLOW/train"
for input in "$FOLLOW"/inputs/*-seed*.json; do
    name=$(basename "$input" .json)
    config="$FOLLOW/frozen/$name.json"
    comet freeze "$input" --pilot-run "$FOLLOW/train" --output "$config"
    run_unit "$config" "$FOLLOW/$name"
done
```

For each condition, average `single_attempt_success` and `oracle_success` over
all 150 cells in the three `scores.json` files. For retry-only success, subtract
the first rate from the second before rounding to one decimal place as a
percentage. Compare with the [published rates](results.md#rebuilding-earlier-l4-rebuild-after-2-tool-calls).
For [median time](results.md#raising-the-budget-l4-1800-seconds), use each
cell's [`elapsed_seconds` once](compute.md#correction-to-the-1800-second-record).
The AgentKV deadline comparison also changed hosts. No full-cache or R-KV
measurement was recorded at 1,800 seconds.

# Reproduce COMET

[Project overview](../README.md) · [Study index](README.md) · [Full results](results.md)

Run the shell commands below from the repository root.

```bash
git clone https://github.com/looooonk/comet.git
cd comet
export COMET_REPO="$PWD"
export COMET_STORAGE=/path/to/persistent/storage
export COMET_ENV="$COMET_STORAGE/environments/comet-hybrid"
export COMET_APPWORLD_ROOT="$COMET_STORAGE/appworld"
source scripts/runtime_caches.sh
bash scripts/setup_runtime.sh hybrid "$COMET_ENV"
bash scripts/download_assets.sh "$COMET_ENV" "$COMET_APPWORLD_ROOT" --model-9b-hybrid
source scripts/activate_runtime.sh hybrid
export COMET_MODEL_PATH="$HF_HOME/hub/models--Qwen--Qwen3.5-9B/snapshots/c202236235762e1c871ad0ccb60c8ee5ba337b9a"
export COMET_MODEL="$COMET_MODEL_PATH"
comet doctor --gpu
```

**Requirements:** Python 3.12, uv 0.13.0, Linux x86_64 with a CUDA 12.x
toolkit and a C compiler, and one GPU with at least 24 GB. The model and the
AppWorld data are downloaded by the script above and are not committed.

**Example GPU run:** these commands rerun one unit of the L4 test table, AgentKV
at 90% retention without a rebuild at seed 17 (16 of 50 in the table), in
about 4.8 hours on one NVIDIA L4:

```bash
export COMET_RUNTIME_PROFILE=hybrid
export COMET_CONFIG="$COMET_REPO/configs/qwen9b/l4/test50-recovery-mirror-v1-n3-seed17.json"
export COMET_RUN="$COMET_STORAGE/runs/l4-n3-seed17"
comet validate "$COMET_CONFIG"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
comet analyze "$COMET_RUN" --output "$COMET_RUN/analysis.json"
```

The other units of that table are the files
`configs/qwen9b/l4/test50-recovery-mirror-v1-{n,m,d}3-seed{17,29,31}.json`
(never, fixed and dynamic) and `test50-full-control-v1-seed{17,29,31}.json`.
Sampling is seeded, but the budget is wall-clock time, so a rerun on another
host can differ by a few tasks.

Use the [L4 run map](README.md#l4-run-map) to locate the complete grid and its cell exports.

The compression figure can be redrawn from committed data in seconds, without
a GPU:

```bash
export COMET_ENV="$COMET_REPO/.venv-cpu"
bash scripts/setup_runtime.sh cpu "$COMET_ENV"
uv pip install --python "$COMET_ENV/bin/python" -e '.[plots]'
source scripts/activate_runtime.sh cpu
comet plot-aggressivity documents/records/qwen9b/analysis/test50-final-analysis.json \
  --y-limits 0 50 --output test50-compression.png
```

More detail: [setup](../documents/setup.md), [running and scoring a study](../documents/experiments.md),
[checking a host first](../documents/validation/README.md) and the
[measurement and provenance guide](reproducibility.md).

**Large files and checkpoints:** Raw run directories with
transcripts and saved environments are kept in external project storage; the
records identify them by hash.

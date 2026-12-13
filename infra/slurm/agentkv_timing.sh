#!/usr/bin/env bash
#SBATCH --job-name=g4-timing
#SBATCH --partition=burst
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --array=0-2%1
#SBATCH --no-requeue
#SBATCH --open-mode=append

# Supply site-specific account and A6000 GPU selection at submission.
set -euo pipefail
: "${COMET_REPO:?Set COMET_REPO}"
: "${COMET_STUDY_RUN:?Set COMET_STUDY_RUN to a persistent absolute directory}"
: "${COMET_EXPECTED_COMMIT:?Pin the launch revision}"
: "${SLURM_ARRAY_TASK_ID:?Submit as a Slurm array}"
cd "$COMET_REPO"
[[ "$COMET_STUDY_RUN" = /* ]]
[[ "$(git rev-parse HEAD)" == "$COMET_EXPECTED_COMMIT" ]]
git diff --quiet HEAD
[[ "$(nvidia-smi --query-gpu=name --format=csv,noheader)" == "NVIDIA RTX A6000" ]]
unset COMET_INTEGRATION_SMOKE COMET_MAX_CELLS
export COMET_RUNTIME_PROFILE=hybrid
source scripts/activate_runtime.sh hybrid
block="$COMET_STUDY_RUN/block-$SLURM_ARRAY_TASK_ID"
mkdir -p "$block"
exec 9>"$block/.timing.lock"
flock -n 9 || exit 1
python scripts/agentkv_timing.py "$COMET_STUDY_RUN" --prepare-block "$SLURM_ARRAY_TASK_ID" > "$block/order.txt"
while read -r arm; do
    export COMET_CONFIG="$block/configs/$arm.json" COMET_RUN="$block/$arm" COMET_RESUME=0
    if [[ -f "$COMET_RUN/manifest.json" ]]; then export COMET_RESUME=1; fi
    bash scripts/run_experiment.sh </dev/null
    comet evaluate "$COMET_RUN" </dev/null
    comet analyze "$COMET_RUN" --output "$COMET_RUN/analysis.json" </dev/null
done < "$block/order.txt"

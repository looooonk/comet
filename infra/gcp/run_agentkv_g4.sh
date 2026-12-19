#!/usr/bin/env bash
# Run Yihan's nine test50 units on one qualified L4. Use a persistent output directory.
# Usage: bash infra/gcp/run_agentkv_g4.sh OUTPUT_DIR [COMPLETED_L4_TRAIN_PILOT]
set -euo pipefail
if (( $# < 1 || $# > 2 )); then
    echo "Usage: $0 OUTPUT_DIR [COMPLETED_L4_TRAIN_PILOT]" >&2
    exit 2
fi
export COMET_REPO=${COMET_REPO:-$(cd "$(dirname "$0")/../.." && pwd)}
export COMET_RUNTIME_PROFILE=hybrid
root=$(realpath -m "$1")
pilot=$(realpath -m "${2:-$root/train-pilot}")
prepared="$COMET_REPO/configs/qwen9b/l4/prepared"
mkdir -p "$root/frozen"
exec 9>"$root/.g4.lock"
flock -n 9 || { echo "Another G4 worker owns $root" >&2; exit 1; }
source "$COMET_REPO/scripts/activate_runtime.sh" hybrid
[[ "$(nvidia-smi --query-gpu=name --format=csv,noheader)" == "NVIDIA L4" ]]
unset COMET_MAX_CELLS COMET_INTEGRATION_SMOKE
run_unit() {
    export COMET_CONFIG="$1" COMET_RUN="$2" COMET_RESUME=0
    if [[ -f "$COMET_RUN/manifest.json" ]]; then export COMET_RESUME=1; fi
    bash "$COMET_REPO/scripts/run_experiment.sh"
}
if (( $# == 1 )); then
    run_unit "$prepared/test50-pilot-evidence-v1.json" "$pilot"
fi
for arm in n4 m4 d4; do
    for seed in 17 29 31; do
        unit="$arm-seed$seed"
        config="$root/frozen/$unit.json"
        if [[ ! -f "$config" ]]; then
            comet freeze "$prepared/test50-recovery-mirror-v1-$unit.json" \
                --pilot-run "$pilot" --output "$config"
        fi
        echo "Starting $unit"
        run_unit "$config" "$root/$unit"
        comet evaluate "$COMET_RUN"
        comet analyze "$COMET_RUN" --output "$COMET_RUN/analysis.json"
        echo "Scored $unit"
    done
done

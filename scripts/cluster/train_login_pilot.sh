#!/usr/bin/env bash
#SBATCH --job-name=comet-login-pilot
#SBATCH --account=edu
#SBATCH --partition=burst
#SBATCH --gres=gpu:A6000:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --no-requeue
set -euo pipefail
umask 077
source_repo=${1:?Pass the source repository}
revision=${2:?Pass the full source commit}
output=${3:?Pass a fresh absolute output directory}
: "${COMET_HYBRID_SOURCE:?Set the qualified hybrid environment directory}"
: "${COMET_HYBRID_ARCHIVE:?Set its stage_runtime archive}"
: "${COMET_SELECTOR_SOURCE:?Set the pinned AgentKV selector source directory}"
: "${COMET_DATA_SOURCE:?Set the complete AppWorld data directory}"
: "${COMET_MODEL:?Set the pinned model snapshot directory}"
[[ "$output" == /* ]]
mkdir "$output"
nvidia-smi --query-gpu=name --format=csv,noheader > "$output/device.txt"
[[ "$(cat "$output/device.txt")" == "NVIDIA RTX A6000" ]]
scratch=$(mktemp -d "${SLURM_TMPDIR:-${TMPDIR:-/tmp}}/comet-login-XXXXXXXX")
export TMPDIR="$scratch" COMET_REPO="$scratch/repo" COMET_ENV="$scratch/comet-runtime"
export COMET_STORAGE="$scratch/storage" COMET_APPWORLD_ROOT="$scratch/appworld"
export COMET_RUN="$scratch/run" COMET_RUNTIME_PROFILE=hybrid HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$COMET_RUN" "$output/run"
publish() { rsync -a "$COMET_RUN/" "$output/run/"; }
(while sleep 180; do publish; done) &
sync_pid=$!
finish() {
    status=$?
    trap - EXIT
    kill "$sync_pid" 2>/dev/null || true
    wait "$sync_pid" 2>/dev/null || true
    publish || exit 1
    rm -rf -- "$scratch"
    exit "$status"
}
trap finish EXIT
trap 'exit 143' TERM
git clone -q --no-checkout --no-hardlinks "$source_repo" "$COMET_REPO"
cd "$COMET_REPO"
git checkout -q --detach "$revision"
[[ "$(git rev-parse HEAD)" == "$revision" ]]
export COMET_CONFIG="$COMET_REPO/configs/qwen9b/a6000/train-login-recovery-v1.json"
python3.12 scripts/stage_runtime.py stage "$COMET_HYBRID_SOURCE" "$COMET_HYBRID_ARCHIVE" "$COMET_ENV" > "$output/runtime.json"
python3.12 -m venv --without-pip "$scratch/bootstrap"
cp "$scratch/bootstrap/pyvenv.cfg" "$COMET_ENV/pyvenv.cfg"
for name in python python3 python3.12; do
    ln -sfn "$(readlink -f "$(command -v python3.12)")" "$COMET_ENV/bin/$name"
done
"$COMET_ENV/bin/python" - <<'PY'
import json
import os
import runpy
import sysconfig
from pathlib import Path

repo = Path(os.environ["COMET_REPO"])
selectors = Path(os.environ["COMET_SELECTOR_SOURCE"])
marker = Path(os.environ["COMET_ENV"]) / ".comet-runtime.json"
saved = json.loads(marker.read_text())
expected = runpy.run_path(str(repo / "src/comet/runtime.py"))["identity"](repo, "hybrid")
if not saved["ready"] or any(saved[k] != expected[k] for k in ("locks", "profile")):
    raise ValueError("Staged runtime differs from the study locks")
if not (selectors / "comet_agentkv/__init__.py").is_file():
    raise ValueError("Missing pinned AgentKV selectors")
paths = [str(repo / "src"), str(selectors)]
Path(sysconfig.get_path("purelib"), "zz_login_pilot.pth").write_text(
    f"import sys; sys.path[:0] = {paths!r}\n"
)
marker.write_text(json.dumps(dict(expected, ready=True)) + "\n")
PY
source scripts/activate_runtime.sh hybrid
comet validate "$COMET_CONFIG" > "$output/config-validation.json"
mkdir -p "$COMET_APPWORLD_ROOT/data/tasks"
for name in api_docs base_dbs datasets version.txt; do
    cp -aL "$COMET_DATA_SOURCE/$name" "$COMET_APPWORLD_ROOT/data/"
done
python - "$COMET_CONFIG" > "$scratch/tasks.txt" <<'PY'
import sys
from comet.config import Experiment

study = Experiment.load(sys.argv[1])
print("\n".join(sorted(set(study.task_ids) | {study.environment_warmup.task_id})))
PY
while read -r task; do
    cp -aL "$COMET_DATA_SOURCE/tasks/$task" "$COMET_APPWORLD_ROOT/data/tasks/"
done < "$scratch/tasks.txt"
bash scripts/run_experiment.sh
publish
comet evaluate "$COMET_RUN"
comet analyze "$COMET_RUN" --output "$COMET_RUN/analysis.json"

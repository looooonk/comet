#!/usr/bin/env bash
# A6000 qualification pilots for the test50 x recovery final configurations.
# Runs the fixed-at-4 pilot (8 dev cells) and the fixed-at-2 pilot (2 dev
# cells) with the same staging pattern as the verified 2026-11-29 A6000 smoke
# worker; results are synced to the persistent work directory and serve as
# the freeze evidence for the final configurations. Not study data.
set -euo pipefail
umask 027
work="${1:?Missing work directory}"
shared=/insomnia001/depts/edu/users/th3213/comet-20261016
archive="$shared/cache/hybrid-runtime-v2.tar"
archive_env="$shared/environments/qwen-hybrid"
aw_input="$(dirname "$work")/appworld/data"
expected=$(cat "$work/COMMIT")
persist="$work/pilot-results"
persist_main="$persist/trig4"
persist_trig="$persist/trig2"
mkdir -p "$persist_main" "$persist_trig"
local_dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/comet-t50pilot-${SLURM_JOB_ID}-XXXXXX")
result_main="$local_dir/pilot-trig4"
result_trig="$local_dir/pilot-trig2"
mkdir -p "$result_main" "$result_trig"
resume_main=0
resume_trig=0
if test -f "$persist_main/manifest.json"; then
    cp -a "$persist_main/." "$result_main/"
    resume_main=1
fi
if test -f "$persist_trig/manifest.json"; then
    cp -a "$persist_trig/." "$result_trig/"
    resume_trig=1
fi
sync_out() {
    cp -a "$result_main/." "$persist_main/" 2>/dev/null || true
    cp -a "$result_trig/." "$persist_trig/" 2>/dev/null || true
    cp -a "$local_dir/device.txt" "$persist/" 2>/dev/null || true
}
publish() {
    code=$?
    trap - EXIT
    set +e
    sync_out
    printf '%s\n' "$code" > "$persist/pilot-exit-code-${SLURM_JOB_ID}"
    rm -rf -- "$local_dir"
    exit "$code"
}
trap publish EXIT
trap 'exit 143' TERM
export TMPDIR="$local_dir"
export COMET_REPO="$local_dir/repo" COMET_ENV="$local_dir/comet-runtime"
export COMET_STORAGE="$local_dir/storage" COMET_RUNTIME_PROFILE=hybrid
export COMET_APPWORLD_ROOT="$local_dir/appworld"
export PATH="/insomnia001/depts/edu/users/sh4421/comet-20261017-baseline/tools/bin:$PATH"
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
export COMET_LOCAL_MODEL=1
export COMET_MODEL="$shared/cache/huggingface/hub/models--Qwen--Qwen3.5-9B/snapshots/c202236235762e1c871ad0ccb60c8ee5ba337b9a"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | tee "$local_dir/device.txt"
grep -q '^NVIDIA RTX A6000,' "$local_dir/device.txt"
test "$(git -C "$work/repo" rev-parse HEAD)" = "$expected"
git clone -q --no-hardlinks --no-checkout "$work/repo" "$COMET_REPO"
git -C "$COMET_REPO" checkout -q --detach "$expected"
main_config="$COMET_REPO/configs/qwen9b/a6000/pilot-test50-recovery-v1.json"
trig_config="$COMET_REPO/configs/qwen9b/a6000/pilot-test50-recovery-trig2-v1.json"
cd "$COMET_REPO"
echo "Staging the pinned hybrid environment on node-local disk"
python3.12 scripts/stage_runtime.py stage "$archive_env" "$archive" "$COMET_ENV" > "$local_dir/runtime-staging.json"
python3.12 -m venv --without-pip --symlinks "$local_dir/python-bootstrap"
cp "$local_dir/python-bootstrap/pyvenv.cfg" "$COMET_ENV/pyvenv.cfg"
python_real=$(readlink -f "$(command -v python3.12)")
for name in python python3 python3.12; do ln -sfn "$python_real" "$COMET_ENV/bin/$name"; done
"$COMET_ENV/bin/python" - "$COMET_REPO" "$COMET_ENV" "$shared/checkouts/qwen-hybrid/vendor/agentkv-selectors" <<'PY'
import json
import runpy
import sys
import sysconfig
from pathlib import Path
repo, env, selectors = map(Path, sys.argv[1:])
marker = env / ".comet-runtime.json"
saved = json.loads(marker.read_text())
expected = runpy.run_path(str(repo / "src/comet/runtime.py"))["identity"](repo, "hybrid")
if not saved.get("ready") or saved["profile"] != expected["profile"] or saved["locks"] != expected["locks"]:
    raise RuntimeError("Pinned repository and staged runtime differ")
if not (selectors / "comet_agentkv/__init__.py").is_file():
    raise RuntimeError("Pinned AgentKV selectors are unreadable")
pth = Path(sysconfig.get_path("purelib")) / "zz_comet_t50pilot.pth"
pth.write_text(f"import sys; sys.path[:0] = {[str(repo / 'src'), str(selectors)]!r}\n")
marker.write_text(json.dumps({**expected, "ready": True}, indent=2) + "\n")
PY
source scripts/activate_runtime.sh hybrid
test "$(comet --help | wc -l)" -gt 1
mkdir -p "$COMET_APPWORLD_ROOT/data/tasks"
for name in api_docs base_dbs datasets version.txt; do
    cp -aL "$aw_input/$name" "$COMET_APPWORLD_ROOT/data/"
done
for task in 0d8a4ee_2 23cf851_2 82e2fac_1; do
    cp -aL "$aw_input/tasks/$task" "$COMET_APPWORLD_ROOT/data/tasks/"
done
comet validate "$main_config" > "$result_main/config-validation.json"
comet validate "$trig_config" > "$result_trig/config-validation.json"
sync_out
echo "Running fixed-at-4 pilot (resume=${resume_main})"
export COMET_CONFIG="$main_config"
export COMET_RUN="$result_main"
export COMET_RESUME="$resume_main"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
sync_out
echo "Running fixed-at-2 pilot (resume=${resume_trig})"
export COMET_CONFIG="$trig_config"
export COMET_RUN="$result_trig"
export COMET_RESUME="$resume_trig"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
sync_out
echo "TEST50-RECOVERY-PILOTS-DONE"

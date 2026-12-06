#!/usr/bin/env bash
# test50 x recovery (A6000 cohort): run one seed's frozen main configuration
# (250 cells) and its fixed-at-2 trigger ablation (50 cells) on node-local
# storage, syncing results to the persistent work directory so a resubmission
# resumes where the previous attempt stopped (completed cells are skipped by
# the runner). Staging mirrors the verified 2026-11-29 A6000 smoke worker.
#
# Fail-safe: each phase first waits (up to 60 minutes, re-checking every 5
# minutes) until the phase's declared commit is checked out and its frozen
# configuration is present, so jobs may be submitted before the freeze lands.
# The phase commit is read from $WORK/COMMIT-MAIN / $WORK/COMMIT-TRIG2
# (fallback: $WORK/COMMIT); once a phase has launched, its commit file must
# not change, because resume requires the original code provenance.
set -euo pipefail
umask 027
work="${1:?Missing work directory}"
seed="${2:?Missing seed}"
shared=/insomnia001/depts/edu/users/th3213/comet-20261016
archive="$shared/cache/hybrid-runtime-v2.tar"
archive_env="$shared/environments/qwen-hybrid"
aw_input="$(dirname "$work")/appworld/data"
persist="$work/results/seed${seed}"
persist_main="$persist/main"
persist_trig="$persist/trig2"
mkdir -p "$persist_main" "$persist_trig"
local_dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/comet-t50rec-${SLURM_JOB_ID}-XXXXXX")
result_main="$local_dir/results-main"
result_trig="$local_dir/results-trig2"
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
( while sleep 600; do sync_out; done ) &
sync_pid=$!
publish() {
    code=$?
    trap - EXIT
    set +e
    kill "$sync_pid" 2>/dev/null
    sync_out
    printf '%s\n' "$code" > "$persist/worker-exit-code-${SLURM_JOB_ID}"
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
git clone -q --no-hardlinks --no-checkout "$work/repo" "$COMET_REPO"

config_is_frozen() {
    python3.12 - "$1" <<'PY'
import json
import sys
try:
    data = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(1)
frozen = data.get("frozen")
if not frozen or not frozen.get("settings_digest") or not frozen.get("pilot_evidence"):
    sys.exit(1)
sys.exit(0)
PY
}

prepare_phase() {
    # $1 = commit file, $2 = config path inside the checkout.
    local commit_file="$1" config_path="$2" deadline commit
    deadline=$(( $(date +%s) + 3600 ))
    while true; do
        commit=$(cat "$commit_file" 2>/dev/null || cat "$work/COMMIT")
        git -C "$COMET_REPO" fetch -q origin main || true
        git -C "$COMET_REPO" checkout -q --detach "$commit" || true
        if test "$(git -C "$COMET_REPO" rev-parse HEAD)" = "$commit" \
            && config_is_frozen "$COMET_REPO/$config_path"; then
            echo "Phase ready at commit $commit with frozen $config_path"
            return 0
        fi
        if test "$(date +%s)" -ge "$deadline"; then
            echo "Frozen configuration $config_path not ready after 60 minutes" >&2
            return 1
        fi
        echo "Waiting for frozen $config_path (declared commit $commit)"
        sleep 300
    done
}

main_rel="configs/qwen9b/a6000/test50-recovery-v1-seed${seed}.json"
trig_rel="configs/qwen9b/a6000/test50-recovery-trig2-v1-seed${seed}.json"
prepare_phase "$work/COMMIT-MAIN" "$main_rel"
main_config="$COMET_REPO/$main_rel"
trig_config="$COMET_REPO/$trig_rel"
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
pth = Path(sysconfig.get_path("purelib")) / "zz_comet_t50rec.pth"
pth.write_text(f"import sys; sys.path[:0] = {[str(repo / 'src'), str(selectors)]!r}\n")
marker.write_text(json.dumps({**expected, "ready": True}, indent=2) + "\n")
PY
source scripts/activate_runtime.sh hybrid
test "$(comet --help | wc -l)" -gt 1
mkdir -p "$COMET_APPWORLD_ROOT/data/tasks"
for name in api_docs base_dbs datasets version.txt; do
    cp -aL "$aw_input/$name" "$COMET_APPWORLD_ROOT/data/"
done
python3.12 - "$main_config" > "$local_dir/tasklist.txt" <<'PY'
import json
import sys
data = json.load(open(sys.argv[1]))
ids = list(data["task_ids"])
warmup = data.get("environment_warmup", {}).get("task_id")
if warmup and warmup not in ids:
    ids.append(warmup)
print("\n".join(ids))
PY
while read -r task; do
    cp -aL "$aw_input/tasks/$task" "$COMET_APPWORLD_ROOT/data/tasks/"
done < "$local_dir/tasklist.txt"
comet validate "$main_config" > "$result_main/config-validation.json"
sync_out
echo "Running main configuration for seed ${seed} (resume=${resume_main})"
export COMET_CONFIG="$main_config"
export COMET_RUN="$result_main"
export COMET_RESUME="$resume_main"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
sync_out
prepare_phase "$work/COMMIT-TRIG2" "$trig_rel"
comet validate "$trig_config" > "$result_trig/config-validation.json"
sync_out
echo "Running fixed-at-2 ablation for seed ${seed} (resume=${resume_trig})"
export COMET_CONFIG="$trig_config"
export COMET_RUN="$result_trig"
export COMET_RESUME="$resume_trig"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
sync_out
echo "TEST50-RECOVERY-SEED${seed}-DONE"

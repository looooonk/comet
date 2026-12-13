#!/usr/bin/env bash
# test50 recovery mirror (A6000 cohort): run one condition-group x seed unit
# of the fixed-recovery mirror of the canonical test50 grid (see the frozen
# configs/qwen9b/a6000/test50-recovery-mirror-v1-<group>-seed<seed>.json) on node-local
# storage, syncing results to the persistent work directory so a
# resubmission resumes where the previous attempt stopped (completed cells
# are skipped by the runner).
#
# Fail-safe: the phase first waits (up to 60 minutes, re-checking every 5
# minutes) until the declared commit in $WORK/COMMIT-MIRROR is checked
# out and the frozen configuration is present, so jobs may be submitted
# before the freeze lands. Once a unit has launched, that commit file must
# not change, because resume requires the original code provenance.
#
# Model staging uses the shared per-node cache (see prepare_shared_model):
# after the 2026-12-06 disk-full collision of wave-1 jobs 14278148/14278149,
# no job copies the ~19 GB model snapshot into its private directory again.
set -euo pipefail
umask 027
work="${1:?Missing work directory}"
group="${2:?Missing condition group}"
seed="${3:?Missing seed}"
shared=/insomnia001/depts/edu/users/th3213/comet-20261016
archive="$shared/cache/hybrid-runtime-v2.tar"
archive_env="$shared/environments/qwen-hybrid"
aw_input="$(dirname "$work")/appworld/data"
persist="$work/results/${group}-seed${seed}"
mkdir -p "$persist"
local_dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/comet-t50mirror-${SLURM_JOB_ID}-XXXXXX")
result_dir="$local_dir/results"
mkdir -p "$result_dir"
resume=0
if test -f "$persist/manifest.json"; then
    cp -a "$persist/." "$result_dir/"
    resume=1
fi
sync_out() {
    cp -a "$result_dir/." "$persist/" 2>/dev/null || true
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

# --- Shared per-node model cache (staging-collision fix, 2026-12-06) ---
# Identical mechanism to test50_recovery_worker.sh: populate one per-node
# cache copy of the pinned snapshot under flock, then symlink each job's
# expected staging destination at it; scripts/stage_model.py resolves the
# symlink, finds its verified .comet-staged.json marker and skips the copy.
prepare_shared_model() {
    local rev cache_root cache_dir lock_file need_kb free_kb
    rev="$(basename "$COMET_MODEL")"
    cache_root="/tmp/comet-model-cache"
    cache_dir="$cache_root/$rev"
    lock_file="$cache_root/staging.lock"
    mkdir -p "$cache_root"
    (
        flock -x 9
        if ! test -f "$cache_dir/.comet-staged.json"; then
            need_kb=$(python3.12 -c 'import os,sys; root=sys.argv[1]; print(sum(os.path.getsize(os.path.join(root,f)) for f in os.listdir(root) if os.path.isfile(os.path.join(root,f)))//1024 + 4194304)' "$COMET_MODEL")
            free_kb=$(df -Pk /tmp | awk 'NR==2 {print $4}')
            echo "Shared model cache: /tmp free ${free_kb}KB, need ${need_kb}KB"
            if test "$free_kb" -lt "$need_kb"; then
                echo "STAGING PREFLIGHT FAIL: /tmp has ${free_kb}KB free, shared model cache needs ${need_kb}KB" >&2
                exit 1
            fi
            rm -rf "$cache_dir"
            python3.12 "$work/repo/scripts/stage_model.py" "$COMET_MODEL" "$cache_dir"
        fi
    ) 9>"$lock_file"
    mkdir -p "$local_dir/comet-model"
    ln -sfn "$cache_dir" "$local_dir/comet-model/$rev"
    if test -n "${SLURM_TMPDIR:-}" && test "$SLURM_TMPDIR" != "$local_dir"; then
        mkdir -p "$SLURM_TMPDIR/comet-model"
        ln -sfn "$cache_dir" "$SLURM_TMPDIR/comet-model/$rev"
    fi
    echo "Shared model cache ready at $cache_dir"
}
prepare_shared_model

# --- Shared per-node runtime cache (staging-collision fix, 2026-12-06) ---
# stage_runtime.py extracts the ~4.6 GiB pinned runtime archive into the
# job's private directory, and refuses when free space at the destination
# is under the archive size plus 1 GiB. A node /tmp is about 50 GiB and
# already holds the ~19 GiB shared model cache, so a second or third job
# landing on one node could no longer pass that check (the mirror units and
# wave-1 seed31 died in seconds with "Insufficient job-local storage for
# runtime staging"). Instead the archive is staged ONCE per node into a
# shared cache (stage_runtime.py is idempotent: with its marker present
# and matching, it verifies and copies nothing), and each job mirrors the
# staged tree into its own COMET_ENV with symlinks (cp -rs creates real
# directories and symlinked files). The files a job must own privately
# stay private: the runtime identity marker is replaced by a real copy
# (the setup step below rewrites it for this job's checkout), pyvenv.cfg
# and the bin/python links are removed from the mirror (the steps below
# recreate them for this job), and the per-job .pth file lands in the
# mirrored site-packages, which is a real directory. The cache's own
# bin/python links are pointed at the system python once, under the same
# flock, so the staged tree's entry points work for every job. This
# changes only where bytes sit on the node: the comet package code, the
# checked-out commit and the frozen configurations are untouched, so
# resume provenance is unaffected.
prepare_shared_runtime() {
    local cache_root cache_dir lock_file python_real name
    cache_root="/tmp/comet-runtime-cache"
    cache_dir="$cache_root/hybrid-runtime-v2"
    lock_file="$cache_root/staging.lock"
    mkdir -p "$cache_root"
    (
        flock -x 9
        python3.12 "$COMET_REPO/scripts/stage_runtime.py" stage "$archive_env" "$archive" "$cache_dir" \
            > "$local_dir/runtime-staging.json"
        if ! test -f "$cache_dir/.comet-shared-python"; then
            python_real=$(readlink -f "$(command -v python3.12)")
            for name in python python3 python3.12; do
                ln -sfn "$python_real" "$cache_dir/bin/$name"
            done
            touch "$cache_dir/.comet-shared-python"
        fi
    ) 9>"$lock_file"
    mkdir -p "$COMET_ENV"
    cp -rs "$cache_dir/." "$COMET_ENV/"
    rm -f "$COMET_ENV/pyvenv.cfg" \
        "$COMET_ENV/bin/python" "$COMET_ENV/bin/python3" "$COMET_ENV/bin/python3.12" \
        "$COMET_ENV/.comet-runtime.json"
    cp "$cache_dir/.comet-runtime.json" "$COMET_ENV/.comet-runtime.json"
    echo "Shared runtime cache ready at $cache_dir"
}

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

config_rel="configs/qwen9b/a6000/test50-recovery-mirror-v1-${group}-seed${seed}.json"
prepare_phase "$work/COMMIT-MIRROR" "$config_rel"
config="$COMET_REPO/$config_rel"
cd "$COMET_REPO"
echo "Staging the pinned hybrid environment on node-local disk"
prepare_shared_runtime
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
pth = Path(sysconfig.get_path("purelib")) / "zz_comet_t50mirror.pth"
pth.write_text(f"import sys; sys.path[:0] = {[str(repo / 'src'), str(selectors)]!r}\n")
marker.write_text(json.dumps({**expected, "ready": True}, indent=2) + "\n")
PY
source scripts/activate_runtime.sh hybrid
test "$(comet --help | wc -l)" -gt 1
mkdir -p "$COMET_APPWORLD_ROOT/data/tasks"
for name in api_docs base_dbs datasets version.txt; do
    cp -aL "$aw_input/$name" "$COMET_APPWORLD_ROOT/data/"
done
python3.12 - "$config" > "$local_dir/tasklist.txt" <<'PY'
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
comet validate "$config" > "$result_dir/config-validation.json"
sync_out
echo "Running mirror unit ${group} for seed ${seed} (resume=${resume})"
export COMET_CONFIG="$config"
export COMET_RUN="$result_dir"
export COMET_RESUME="$resume"
bash scripts/run_experiment.sh
comet evaluate "$COMET_RUN"
sync_out
echo "TEST50-MIRROR-${group}-SEED${seed}-DONE"

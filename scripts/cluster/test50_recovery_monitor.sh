#!/usr/bin/env bash
# Monitor for the three test50 x recovery seed jobs (17, 29, 31).
#
# Polls only the job IDs recorded in $WORK/monitor/job-seed<seed>.id. When a
# job ends without both run manifests completed, it resubmits the same job
# script (the worker resumes; completed cells are skipped), at most 3
# resubmissions per seed. A seed is DONE when both its main and ablation run
# manifests report status completed. Touch $WORK/monitor/STOP to stop the
# monitor without resubmitting anything. The monitor never touches any other
# job, including other jobs of the same account.
set -uo pipefail
work="${1:?Missing work directory}"
state="$work/monitor"
mkdir -p "$state"
log="$state/monitor.log"
max_resubmits=3

logmsg() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >> "$log"; }

manifest_completed() {
    python3 - "$1" <<'PY'
import json
import sys
try:
    with open(sys.argv[1] + "/manifest.json") as stream:
        manifest = json.load(stream)
except Exception:
    sys.exit(1)
sys.exit(0 if manifest.get("status") == "completed" else 1)
PY
}

seed_completed() {
    manifest_completed "$work/results/seed$1/main" && manifest_completed "$work/results/seed$1/trig2"
}

job_state() {
    sacct -j "$1" -X --format=State --noheader 2>/dev/null | head -1 | tr -d ' '
}

resubmit() {
    local seed="$1" attempts="$2" new_id
    new_id=$(bash "$work/repo/scripts/cluster/test50_recovery_submit.sh" "$work" "$seed" | cut -d';' -f1 | tr -cd '0-9')
    if [ -z "$new_id" ]; then
        logmsg "seed $seed: resubmission failed (no job id returned)"
        return 1
    fi
    printf '%s\n' "$new_id" > "$state/job-seed$seed.id"
    printf '%s\n' "$attempts" > "$state/submissions-seed$seed"
    logmsg "seed $seed: resubmitted as job $new_id (submission $attempts)"
}

logmsg "monitor started (pid $$) for work $work"
while true; do
    if [ -f "$state/STOP" ]; then
        logmsg "STOP file present; monitor exiting without further action"
        exit 0
    fi
    all_final=1
    for seed in 17 29 31; do
        if [ -f "$state/done-seed$seed" ] || [ -f "$state/failed-seed$seed" ]; then
            continue
        fi
        all_final=0
        id_file="$state/job-seed$seed.id"
        if [ ! -f "$id_file" ]; then
            logmsg "seed $seed: no job id recorded; not monitored"
            continue
        fi
        jid=$(cat "$id_file")
        submissions=$(cat "$state/submissions-seed$seed" 2>/dev/null || echo 1)
        st=$(job_state "$jid")
        case "$st" in
            RUNNING|PENDING|CONFIGURING|COMPLETING|SUSPENDED|REQUEUED)
                ;;
            COMPLETED)
                if seed_completed "$seed"; then
                    touch "$state/done-seed$seed"
                    logmsg "seed $seed: job $jid completed and both manifests completed; DONE"
                else
                    logmsg "seed $seed: job $jid COMPLETED but run manifests are incomplete"
                    st="FAILED"
                fi
                ;;
            "")
                logmsg "seed $seed: job $jid has no accounting state yet"
                ;;
            *)
                logmsg "seed $seed: job $jid ended in state $st (submission $submissions)"
                ;;
        esac
        if [ "$st" = "FAILED" ] || [ "$st" = "TIMEOUT" ] || [ "$st" = "CANCELLED" ] || \
           [ "$st" = "NODE_FAIL" ] || [ "$st" = "OUT_OF_MEMORY" ] || [ "$st" = "PREEMPTED" ] || \
           [ "$st" = "BOOT_FAIL" ] || [ "$st" = "DEADLINE" ]; then
            resubmits=$((submissions - 1))
            if [ "$resubmits" -lt "$max_resubmits" ]; then
                resubmit "$seed" $((submissions + 1)) || true
            else
                touch "$state/failed-seed$seed"
                logmsg "seed $seed: resubmission limit ($max_resubmits) reached; giving up"
            fi
        fi
    done
    if [ "$all_final" -eq 1 ]; then
        logmsg "all seeds are done or failed; monitor exiting"
        exit 0
    fi
    sleep 300
done

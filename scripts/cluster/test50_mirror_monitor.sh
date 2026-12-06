#!/usr/bin/env bash
# Monitor for the test50 recovery mirror units (21 condition groups x seeds
# 17/29/31 = 63 units).
#
# Polls only the job IDs recorded in $WORK/monitor/job-<group>-seed<seed>.id.
# When a job ends without its run manifest completed, it resubmits the same
# unit (the worker resumes; completed cells are skipped), at most 8
# resubmissions per unit. A unit is DONE when its run manifest reports
# status completed. Touch $WORK/monitor/STOP to stop the monitor without
# resubmitting anything. The monitor never touches any other job.
#
# Single instance: the monitor holds an flock on $WORK/monitor/monitor.lock
# for its whole lifetime; a second invocation exits immediately. (Login
# node ps cannot be trusted for this check: there are two login nodes and
# ps only shows the node you land on.)
set -uo pipefail
work="${1:?Missing work directory}"
state="$work/monitor"
mkdir -p "$state"
exec 9>"$state/monitor.lock"
if ! flock -n 9; then
    echo "test50_mirror_monitor: another instance holds $state/monitor.lock; exiting" >&2
    exit 1
fi
log="$state/monitor.log"
max_resubmits=8
groups="n1 n2 n3 m1 m2 m3 m4 m5 m6 m7 m8 m9 d1 d2 d3 d4 d5 d6 d7 d8 d9"
seeds="17 29 31"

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

job_state() {
    sacct -j "$1" -X --format=State --noheader 2>/dev/null | head -1 | tr -d ' '
}

resubmit() {
    local group="$1" seed="$2" attempts="$3" new_id
    new_id=$(bash "$work/repo/scripts/cluster/test50_mirror_submit.sh" "$work" "$group" "$seed" | cut -d';' -f1 | tr -cd '0-9')
    if [ -z "$new_id" ]; then
        logmsg "unit $group seed $seed: resubmission failed (no job id returned)"
        return 1
    fi
    printf '%s\n' "$new_id" > "$state/job-${group}-seed${seed}.id"
    printf '%s\n' "$attempts" > "$state/submissions-${group}-seed${seed}"
    logmsg "unit $group seed $seed: resubmitted as job $new_id (submission $attempts)"
}

logmsg "mirror monitor started (pid $$) for work $work"
while true; do
    if [ -f "$state/STOP" ]; then
        logmsg "STOP file present; monitor exiting without further action"
        exit 0
    fi
    all_final=1
    for group in $groups; do
        for seed in $seeds; do
            unit="${group}-seed${seed}"
            if [ -f "$state/done-$unit" ] || [ -f "$state/failed-$unit" ]; then
                continue
            fi
            all_final=0
            id_file="$state/job-$unit.id"
            if [ ! -f "$id_file" ]; then
                logmsg "unit $unit: no job id recorded; not monitored"
                continue
            fi
            jid=$(cat "$id_file")
            submissions=$(cat "$state/submissions-$unit" 2>/dev/null || echo 1)
            st=$(job_state "$jid")
            case "$st" in
                RUNNING|PENDING|CONFIGURING|COMPLETING|SUSPENDED|REQUEUED)
                    ;;
                COMPLETED)
                    if manifest_completed "$work/results/$unit"; then
                        touch "$state/done-$unit"
                        logmsg "unit $unit: job $jid completed and manifest completed; DONE"
                    else
                        logmsg "unit $unit: job $jid COMPLETED but run manifest is incomplete"
                        st="FAILED"
                    fi
                    ;;
                "")
                    logmsg "unit $unit: job $jid has no accounting state yet"
                    ;;
                *)
                    logmsg "unit $unit: job $jid ended in state $st (submission $submissions)"
                    ;;
            esac
            if [ "$st" = "FAILED" ] || [ "$st" = "TIMEOUT" ] || [ "$st" = "CANCELLED" ] || \
               [ "$st" = "NODE_FAIL" ] || [ "$st" = "OUT_OF_MEMORY" ] || [ "$st" = "PREEMPTED" ] || \
               [ "$st" = "BOOT_FAIL" ] || [ "$st" = "DEADLINE" ]; then
                resubmits=$((submissions - 1))
                if [ "$resubmits" -lt "$max_resubmits" ]; then
                    resubmit "$group" "$seed" $((submissions + 1)) || true
                else
                    touch "$state/failed-$unit"
                    logmsg "unit $unit: resubmission limit ($max_resubmits) reached; giving up"
                fi
            fi
        done
    done
    if [ "$all_final" -eq 1 ]; then
        logmsg "all units are done or failed; monitor exiting"
        exit 0
    fi
    sleep 300
done

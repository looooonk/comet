#!/usr/bin/env bash
# One-shot staggered submission of all 24 test50 grid completion units
# (8 condition groups x seeds 17/29/31). Units alternate between the burst
# default and the short partition (recorded per unit in
# $work/monitor/partition-<group>-seed<seed> so monitor resubmissions keep
# the same partition). A sbatch --test-only estimate for every unit is
# logged to $work/logs/test-only.log before its real submission. Units are
# submitted ~20 seconds apart so first-time runtime staging does not storm
# the shared filesystem in the same second (model staging itself is
# serialized per node by the shared-cache flock in the worker).
set -uo pipefail
work="${1:?Missing work directory}"
mkdir -p "$work/logs" "$work/monitor"
test_log="$work/logs/test-only.log"
: > "$test_log"
i=0
for group in g1 g2 g3 g4 g5 g6 g7 g8; do
    for seed in 17 29 31; do
        i=$((i + 1))
        part_file="$work/monitor/partition-${group}-seed${seed}"
        extra=()
        if [ $((i % 2)) -eq 0 ]; then
            printf 'short\n' > "$part_file"
            extra+=(--partition=short)
        else
            rm -f "$part_file"
        fi
        {
            echo "=== unit $i ${group} seed${seed} ${extra[*]:-burst} ==="
            sbatch --test-only \
                --job-name="comet-t50grid-${group}-s${seed}" \
                --export="ALL,WORK=$work" \
                ${extra[@]+"${extra[@]}"} \
                "$work/repo/scripts/cluster/test50_expansion_job.sh" "$group" "$seed"
        } >> "$test_log" 2>&1
        new_id=$(bash "$work/repo/scripts/cluster/test50_expansion_submit.sh" "$work" "$group" "$seed" | cut -d';' -f1 | tr -cd '0-9')
        if [ -z "$new_id" ]; then
            echo "SUBMIT FAILED for unit ${group} seed${seed}" >&2
            exit 1
        fi
        printf '%s\n' "$new_id" > "$work/monitor/job-${group}-seed${seed}.id"
        printf '1\n' > "$work/monitor/submissions-${group}-seed${seed}"
        echo "submitted unit $i ${group} seed${seed} as job $new_id"
        sleep 20
    done
done
echo "ALL-24-UNITS-SUBMITTED"

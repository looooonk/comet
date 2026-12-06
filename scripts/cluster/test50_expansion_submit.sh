#!/usr/bin/env bash
# Submit one condition-group x seed unit of the test50 grid completion and
# print its job ID. Used for the initial submission and by the expansion
# monitor for resubmissions.
# Optional per-unit partition override: if
# $work/monitor/partition-<group>-seed<seed> exists, its contents are passed
# as --partition (the initial submission alternates units across burst and
# short; seed 17/29/31 assignments are recorded by
# test50_expansion_submit_all.sh).
set -euo pipefail
work="${1:?Missing work directory}"
group="${2:?Missing condition group}"
seed="${3:?Missing seed}"
mkdir -p "$work/logs"
extra=()
part_file="$work/monitor/partition-${group}-seed${seed}"
if [ -f "$part_file" ]; then
    extra+=(--partition="$(tr -d '[:space:]' < "$part_file")")
fi
sbatch --parsable \
    --job-name="comet-t50grid-${group}-s${seed}" \
    --output="$work/logs/job-${group}-s${seed}-%j.log" \
    --export="ALL,WORK=$work" \
    ${extra[@]+"${extra[@]}"} \
    "$work/repo/scripts/cluster/test50_expansion_job.sh" "$group" "$seed"

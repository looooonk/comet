#!/usr/bin/env bash
# Submit one seed job of the test50 x recovery A6000 run and print its job ID.
# Used for the initial submission and by the monitor for resubmissions.
set -euo pipefail
work="${1:?Missing work directory}"
seed="${2:?Missing seed}"
mkdir -p "$work/logs"
sbatch --parsable \
    --job-name="comet-t50rec-s${seed}" \
    --output="$work/logs/job-s${seed}-%j.log" \
    --export="ALL,WORK=$work" \
    "$work/repo/scripts/cluster/test50_recovery_job.sh" "$seed"

#!/usr/bin/env bash
#SBATCH --job-name=comet-t50grid
#SBATCH --account=edu
#SBATCH --partition=burst
#SBATCH --gres=gpu:A6000:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=02:00:00
# One condition-group x seed unit of the test50 grid completion (A6000).
# WORK must name the expansion work directory (see
# test50_expansion_submit.sh); the condition group is $1, the seed is $2.
set -euo pipefail
work="${WORK:?Set WORK to the test50-expansion work directory}"
group="${1:?Missing condition group}"
seed="${2:?Missing seed}"
exec bash "$work/repo/scripts/cluster/test50_expansion_worker.sh" "$work" "$group" "$seed"

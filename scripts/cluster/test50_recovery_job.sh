#!/usr/bin/env bash
#SBATCH --job-name=comet-t50rec
#SBATCH --account=edu
#SBATCH --partition=burst
#SBATCH --gres=gpu:A6000:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=12:00:00
# One seed of the test50 x recovery A6000 run (300 cells). WORK must name the
# staged work directory (see test50_recovery_submit.sh); the seed is $1.
set -euo pipefail
work="${WORK:?Set WORK to the test50-recovery work directory}"
seed="${1:?Missing seed}"
exec bash "$work/repo/scripts/cluster/test50_recovery_worker.sh" "$work" "$seed"

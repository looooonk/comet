#!/usr/bin/env bash
#SBATCH --job-name=comet-t50pilot
#SBATCH --account=edu
#SBATCH --partition=burst
#SBATCH --gres=gpu:a6000:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=02:00:00
# A6000 qualification pilots (freeze evidence) for the test50 x recovery run.
set -euo pipefail
work="${WORK:?Set WORK to the test50-recovery work directory}"
exec bash "$work/repo/scripts/cluster/test50_recovery_pilot_worker.sh" "$work"

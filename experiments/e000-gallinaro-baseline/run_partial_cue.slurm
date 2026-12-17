#!/bin/bash -l
#SBATCH --job-name=e000-partial-10228
#SBATCH --array=0-5%2
#SBATCH --time=06:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=8G

set -eo pipefail
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate "$HOME/conda_envs/nest-env312"
cd "$HOME/spatial-memory-experiments"

REV=c944a909ba176068dc77f1a033afa22861080489
export PYTHONPATH="$HOME/nest-private/install-formation-slots-d1a313e9a/lib/python3.12/site-packages"
test -f "$PYTHONPATH/nest/__init__.py"
ROOT=results/e000/replication-threaded-10228-seed13
ARMS=(trained untrained)
CYCLES=(0 8 10)
ARM="${ARMS[$((SLURM_ARRAY_TASK_ID % 2))]}"
CYCLE="${CYCLES[$((SLURM_ARRAY_TASK_ID / 2))]}"

python -u experiments/e000-gallinaro-baseline/run_replication.py partial-cue \
  "$ROOT/$ARM" "$ROOT/$ARM-partial-$SLURM_ARRAY_JOB_ID-cycle$CYCLE" \
  --cycle "$CYCLE" --percent 10 20 30 50 75 --masks 3 \
  --backend-revision "$REV" --allow-rebuilt-backend

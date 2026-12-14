#!/bin/bash -l
#SBATCH --job-name=e000-threaded
#SBATCH --array=0-1
#SBATCH --time=24:00:00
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
python -c 'import nest; print(nest.__file__); assert "iaf_psc_delta" in nest.node_models'

E000=experiments/e000-gallinaro-baseline
ARMS=(trained untrained)
ARM="${ARMS[$SLURM_ARRAY_TASK_ID]}"
SEED=13
ROOT="results/e000/replication-threaded-${SLURM_ARRAY_JOB_ID}-seed$SEED"

# Exercise training and graph replay briefly on the exact build and thread count.
python -u "$E000/run_replication.py" train "$ROOT/$ARM-check" \
  --small --seed "$SEED" --arm "$ARM" --threads "$SLURM_CPUS_PER_TASK" --backend-revision "$REV"
python -u "$E000/run_replication.py" recall "$ROOT/$ARM-check" "$ROOT/$ARM-check-recall" \
  --backend-revision "$REV"

python -u "$E000/run_replication.py" train "$ROOT/$ARM" \
  --seed "$SEED" --arm "$ARM" --threads "$SLURM_CPUS_PER_TASK" --backend-revision "$REV"
python -u "$E000/run_replication.py" recall "$ROOT/$ARM" "$ROOT/$ARM-recall" \
  --backend-revision "$REV"

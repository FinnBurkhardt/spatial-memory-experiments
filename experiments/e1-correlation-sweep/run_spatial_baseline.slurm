#!/bin/bash -l
#SBATCH --job-name=e1-spatial-baseline
#SBATCH --array=0-1
#SBATCH --time=01:00:00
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
E1=experiments/e1-correlation-sweep
ROOT="results/e1/spatial-baseline-${SLURM_ARRAY_JOB_ID}/width-${SLURM_ARRAY_TASK_ID}"
WIDTHS=(0.0625 0.125)
SIGMA="${WIDTHS[$SLURM_ARRAY_TASK_ID]}"
LAYOUTS=(0 3)
if [ "$SLURM_ARRAY_TASK_ID" -eq 0 ]; then
  LAYOUTS=(0 2 3)
fi

python -u "$E1/generate_layouts.py" "$ROOT/geometry" --seed 13 \
  --excitatory 800 --inhibitory 200 --ensembles 1 --members 80
python -u "$E1/run_spatial_baseline.py" "$ROOT/geometry/layouts.npz" "$ROOT/pilot" \
  --seed 13 --sigma "$SIGMA" --layout-index "${LAYOUTS[@]}" --growth-ms 10000 \
  --threads "$SLURM_CPUS_PER_TASK" --backend-revision "$REV"

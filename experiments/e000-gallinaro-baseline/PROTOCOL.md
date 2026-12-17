# E000 — Gallinaro baseline replication
Status: implemented for software qualification; revision 0.2. Reference-size acceptance criteria are pending.

Question: can the selected Gallinaro 2022 result be reproduced before adding spatial dependence? Start with a single engram formation/recall milestone; subsequent pattern completion and association are separate acceptance milestones.

Use the paper and pinned author code to extract exact parameters, sequence, growth and matching semantics. Record code/paper discrepancies. If the backend differs, classify the result as an adapted replication and explain why. Use uniform kernel only after verifying it reproduces the relevant matching law.

Controls: unstimulated/independent network and reference recall procedure; include untrained and unrelated ensemble controls as required by the selected figure. Measure rate homeostasis, directed connectivity change and recall response. Pattern completion must measure uncued members. Specify figure ID, metric definitions, seeds, time windows, acceptance thresholds, and compute budget before execution. These are currently TBD.

Exit gate: documented source mapping, validated backend semantics, stable reference network, reproduced predeclared target or a documented discrepancy with debugging evidence. No claim of replication until then.

## Candidate first target

Use the single-ensemble repeated-stimulation experiment for the first qualification. The proposed structural target is Fig. 3A (within-ensemble connectivity across cycles). The proposed functional target is Fig. 3B (cue-evoked excitatory population rate as connectivity changes), with the pre/post contrast in Fig. 2F as a cross-check. Fig. 1 uses a separate conditioning protocol, and partial-cue completion is a separate endpoint. [Gallinaro et al. 2022](https://doi.org/10.1371/journal.pcbi.1009836)

| Item | Published repeated-stimulation reference |
| --- | --- |
| Simulator | NEST 2.16.0 |
| Network | 10,000 excitatory and 2,500 inhibitory LIF neurons |
| Initial growth | 500 s, excitatory firing-rate target 8 Hz and background Poisson rate 15 kHz |
| Training ensemble | Randomly selected 10% of excitatory neurons |
| Training | Eight cycles of 150 s at 1.05× background drive in the ensemble and 150 s at background drive |
| Structural plasticity | Axonal and dendritic growth coefficients both 2, calcium time constant 10 s, update interval 100 ms |
| Measurement | Connectivity recorded every 15 s during stimulation. Post-encoding measurements use a nonplastic network. |

The author repository is pinned at `372d8915e752ee925602f58bbdf4187ec2bcd01f`. Start the code audit with the Fig. 2 network simulation and cross-check the exact figure-to-script mapping, cue schedule, weights, delays, units, and readout. Use the paper table above as a source record. A runnable configuration requires reconciliation with the pinned code. [Author network script](https://github.com/juliavg/engram_structural_plasticity/blob/372d8915e752ee925602f58bbdf4187ec2bcd01f/python-simulation/fig2_network_simulation.py)

### Source differences to resolve before the reference run

The pinned Fig. 2 and Fig. 3 single-assembly scripts each request ten training cycles. The paper’s repeated-stimulation section describes eight. The scripts use a 1 ms delay, while the general methods give 1.5 ms. The Fig. 2 script snapshots source and target IDs and leaves the spike-detector connection commented out, so its outputs alone cannot verify the firing-rate panels. The implemented adaptation uses the script’s 1 ms delay and ten cycles, with a readout after cycle eight as well as after cycle ten. [Pinned Fig. 3 single-assembly script](https://github.com/juliavg/engram_structural_plasticity/blob/372d8915e752ee925602f58bbdf4187ec2bcd01f/python-simulation/fig3_overlap_1assembly.py)

## Proposed checks

- Before training, verify a stable firing-rate and E→E degree baseline. During growth and training, verify that projections involving inhibitory neurons remain static.
- Count directed E→E contacts with multiplicity per eligible ordered pair. Track the trained assembly and matched untrained controls through the same checkpoints.
- Compare cue-evoked rates using the same cue in frozen branches. Verify unchanged E→E contacts and element counts. Document whether branches restore full state or replay a saved graph after warm-up.
- Before a reference-size run, confirm the figure target and record comparison windows, baseline tolerances, seed policy, acceptance criteria, and compute budget. If the run uses modern NEST/FastSP, record it as an adaptation and validate native nonspatial matching separately from any Gaussian approximation.

## Local software smoke test

This check uses 80 excitatory and 20 inhibitory neurons, short epochs, and one training pulse. The network starts with an empty E→E projection and uses native nonspatial rewiring. It reconstructs the seeded training prefix independently for the cue and blank branches, freezes both structural rewiring and element growth, then checks E→E eligibility, static projections, and the saved recall state. Cue and blank rates are diagnostic outputs.

Build the pinned NEST/FastSP source with PyNEST enabled and the four models below. Use the Python environment that matches the build. NEST's normal CMake Python development headers and Cython prerequisites apply.

```bash
cmake -S "$NEST_SOURCE" -B "$NEST_BUILD" -DCMAKE_INSTALL_PREFIX="$NEST_PREFIX" \
  -Dwith-python=ON -Dwith-mpi=OFF -Dwith-userdoc=OFF \
  '-Dwith-models=iaf_psc_delta;poisson_generator;spike_recorder;static_synapse'
cmake --build "$NEST_BUILD" --parallel 3
cmake --install "$NEST_BUILD"
source "$NEST_PREFIX/bin/nest_vars.sh"

python3 experiments/e000-gallinaro-baseline/run_smoke.py "$NEW_RUN_DIRECTORY" \
  --backend-revision 420f01de672170826f81475b34f23e10c8855edd
python3 experiments/e000-gallinaro-baseline/smoke_metrics.py "$NEW_RUN_DIRECTORY/observations.json"
python3 -m unittest discover -s experiments/e000-gallinaro-baseline -v
```

## Implemented adaptation

The [versioned schedule](replication_config.json) starts 10,000 excitatory and 2,500 inhibitory neurons with empty E→E connectivity. Growth lasts 500 s. Each of ten cycles has 150 s of exposure and 150 s of rest. The trained arm receives 1.05× the background drive in the assembly during exposure. The untrained arm follows the same schedule with background drive throughout. The two arms use the same seed. The first and second disjoint 10% excitatory blocks serve as the assembly and unrelated control. Using fixed labels is an adaptation for this nonspatial, exchangeable network. The simulator logs counts every 15 s and records within-block recurrent contact density at phase ends.

The runner saves directed E→E graphs with contact multiplicity after growth and after cycles 8 and 10. For each graph, the recall command rebuilds the seeded network separately for blank, assembly-cue, and unrelated-cue trials. All branches start from that graph, get a 2 s background wash-in, then either continue at background for 1 s or receive a 1.05× pulse to the chosen block for 1 s. The wash-in and 1 s measurement window are study choices for this graph replay. The replay starts with fresh neuron dynamics and freezes rewiring and element growth. It verifies the reconstructed static projections, every E→E contact, and preserved element state. Saved graphs support recall after the training allocation ends. A timed-out training trajectory requires a fresh run because dynamical restart is outside this implementation.

The analysis computes a structural contrast from the change in within-assembly contacts per eligible directed pair. The functional contrast uses the change in the assembly-cue response minus the blank response, measured for all excitatory neurons and for the assembly. It subtracts the matching untrained change from both contrasts. The full unrelated-cue responses are saved as a specificity diagnostic. Estimate uncertainty across independent seed pairs once the seed count and acceptance criteria are agreed.

### Small end-to-end check

Run from the project root using qualified PyNEST. On Hambach, set `PYTHONPATH` to the persistent pinned build before running.

```bash
(
  set -e
  E000=experiments/e000-gallinaro-baseline
  REV=420f01de672170826f81475b34f23e10c8855edd
  ROOT=$(mktemp -d)
  for arm in trained untrained; do
    python -u "$E000/run_replication.py" train "$ROOT/$arm" \
      --small --seed 13 --arm "$arm" --backend-revision "$REV"
    python -u "$E000/run_replication.py" recall "$ROOT/$arm" "$ROOT/$arm-recall" \
      --backend-revision "$REV"
  done
  python "$E000/analyze_replication.py" "$ROOT/trained" "$ROOT/trained-recall" \
    "$ROOT/untrained" "$ROOT/untrained-recall"
)
```

For reference-size runs, omit `--small` and use a persistent output directory per arm and seed. Budget each training allocation separately from recall. The 500 s benchmark suggests approximately 60 hours per training arm if the late-growth speed holds through all 3,000 s of training and rest. Actual training throughput and the memory cost of full-size snapshots remain unmeasured. Confirm the partition limit and budget before submitting.

## Exploratory partial-cue replay

Use the saved baseline, cycle-8 and cycle-10 graphs for both arms. Within each checkpoint, replay a blank trial and three nested random masks at each of 10%, 20%, 30%, 50%, and 75% of assembly members. Train no new networks. Match mask IDs across checkpoints and arms. Use the existing frozen wash-in and measurement window. Add independent Poisson drive to the cued neurons at the difference between the full cue and background rates. This leaves uncued members at background drive. Verify structural and element-state invariants after every trial.

Report uncued assembly rate gain above the matched blank, the fraction of uncued members with a positive spike-count difference, and off-assembly excitatory rate gain. Save per-neuron assembly counts and cue masks. The summary includes the first tested percentage for which the median mask has positive spike gain in at least 90% of uncued members. Treat this as a descriptive screening criterion. Interpret it alongside the magnitude of the uncued gain, the untrained curves and off-target activity. A null threshold field means the screen did not meet the criterion at its tested fractions. Seed 13 is one independent network result.

The Hambach script runs one task per arm and checkpoint, with at most two tasks active. It uses the rebuilt backend that passed full-assembly recall.

```bash
cd "$HOME/spatial-memory-experiments"
mkdir -p results/e000/slurm
sbatch --partition=hamstein --output="$PWD/results/e000/slurm/%x-%A_%a.log" \
  experiments/e000-gallinaro-baseline/run_partial_cue.slurm
```

Each completed task writes `partial-cue.json` in a fresh directory beside the original results. Read `median_curve` and `first_percent_with_90pct_uncued_gain` for the summary.

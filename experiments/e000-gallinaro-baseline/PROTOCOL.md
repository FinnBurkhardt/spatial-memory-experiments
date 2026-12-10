# E000 — Gallinaro baseline replication
Status: proposed; revision 0.1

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

The pinned Fig. 2 and Fig. 3 single-assembly scripts each request ten training cycles. The paper’s repeated-stimulation section describes eight. The scripts use a 1 ms delay, while the general methods give 1.5 ms. The Fig. 2 script snapshots source and target IDs and leaves the spike-detector connection commented out, so its outputs alone cannot verify the firing-rate panels. Choose and record the cycle count, delay, and functional measurement for the adapted run before interpreting any replication result. [Pinned Fig. 3 single-assembly script](https://github.com/juliavg/engram_structural_plasticity/blob/372d8915e752ee925602f58bbdf4187ec2bcd01f/python-simulation/fig3_overlap_1assembly.py)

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

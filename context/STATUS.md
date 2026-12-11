# Current status

E000 local software smoke test passed on 2026-12-05. NEST `3.9.0-post0.dev14` was built from `420f01de672170826f81475b34f23e10c8855edd` with `iaf_psc_delta`. The 100-neuron check used native nonspatial rewiring and seed 13. It grew 238 E→E contacts from an empty projection and recorded 281 after training and rest. Cue and blank branches reproduced the same training prefix, and both preserved E→E contacts, element counts and static projections during frozen recall. A second invocation reproduced the saved observations and summary byte for byte. The analysis regenerated the summary from the raw observations. These observations qualify the software path at smoke-test scale.

The [E000 protocol](../experiments/e000-gallinaro-baseline/PROTOCOL.md) records the source pin, paper/code differences and reproduction commands. A reference-size replication remains pending.

The Hambach cluster smoke test passed on 2026-12-10, as reported in the run log. PyNEST loaded from the cluster build with `iaf_psc_delta`, the cue and blank simulations finished, the regenerated summary matched, and the manifest reported `passed`. The cluster run artifacts are under `results/e000/` on Hambach.

The reference-size early-growth benchmark completed on Hambach on 2026-12-10, as reported in the run output. For 12,500 neurons and 1 s of simulated time, setup took 1.31 s, simulation took 10.12 s, diagnostics took 0.84 s, and peak RSS was 1,203,188 KiB. E→E mean indegree reached 4 from an empty projection. The static projections had 2,500,000 E→I contacts and 3,125,000 inhibitory contacts. The recorded excitatory and inhibitory population rates were 0.9485 Hz and 4.2524 Hz during early growth. These measurements describe the initial network build and growth. Budgeting the replication requires timing and memory at representative recurrent connectivity.

The reference-size warm-up benchmark completed on Hambach on 2026-12-10, as reported in the run output. Ten simulated seconds of warm-up took 100.73 s. The three subsequent 1 s windows took 10.28, 10.37 and 10.74 s, with process peak RSS of 1,222,840 KiB. E→E mean indegree increased from 38.3516 to 49.3568 over those windows. Mean excitatory and inhibitory rates were 0.9916 Hz and 4.3204 Hz. Recurrent connectivity was still growing and the excitatory rate was below the published 8 Hz target, so the run profiles early growth before equilibration. Six local unit tests passed for the benchmark and smoke metrics.

The 100 s growth benchmark completed on Hambach using the persistent pinned PyNEST build, as reported in the run output. Warm-up took 892.79 s and three 10 s windows took 302.47 s in total, with process peak RSS of 1,585,556 KiB. Across simulated seconds 100–130, E→E mean indegree rose from 350.91 to 451.05 and the excitatory rate rose from 1.32 to 1.43 Hz across windows. The network was still growing and below the 8 Hz reference target. The next baseline check uses the published 500 s growth duration before measuring rate and connectivity again.

Hambach array 5851 timed out at the four-hour wall limit for seeds 13–15. The last simulated time and peak memory are unknown. The runner now supports periodic warm-up progress logging.

## Next milestone
1. Agree on the adapted reference schedule and delay and lock numerical acceptance criteria, cue windows, seed policy and compute budget.
2. Measure resource use at representative recurrent connectivity before budgeting the full run.
3. Run E000 and validate it before proceeding to a spatial experiment.

Draft protocols are filed under [Gallinaro baseline](../experiments/e000-gallinaro-baseline/PROTOCOL.md) and [spatial congruence](../experiments/spatial-congruence/PROTOCOL.md).

Open: backend API/version, package manager, directory/package name, compute budget, scheduler, baseline tolerances, output format, license, publication scope. Record actual commands and results as work progresses.

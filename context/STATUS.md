# Current status

E000 local software smoke test passed on 2026-12-05. NEST `3.9.0-post0.dev14` was built from `420f01de672170826f81475b34f23e10c8855edd` with `iaf_psc_delta`. The 100-neuron check used native nonspatial rewiring and seed 13. It grew 238 E→E contacts from an empty projection and recorded 281 after training and rest. Cue and blank branches reproduced the same training prefix, and both preserved E→E contacts, element counts and static projections during frozen recall. A second invocation reproduced the saved observations and summary byte for byte. The analysis regenerated the summary from the raw observations. These observations qualify the software path at smoke-test scale.

The [E000 protocol](../experiments/e000-gallinaro-baseline/PROTOCOL.md) records the source pin, paper/code differences and reproduction commands. A reference-size replication remains pending.

## Next milestone
1. Agree on the adapted reference schedule and delay and lock numerical acceptance criteria, cue windows, seed policy and compute budget.
2. Implement the reference-size run and measure representative resource use locally before seeking approval for a full-duration run.
3. Run E000 and validate it before proceeding to a spatial experiment.

Draft protocols are filed under [Gallinaro baseline](../experiments/e000-gallinaro-baseline/PROTOCOL.md) and [spatial congruence](../experiments/spatial-congruence/PROTOCOL.md).

Open: backend API/version, package manager, directory/package name, compute budget, scheduler, baseline tolerances, output format, license, publication scope. Record actual commands and results as work progresses.

# Model specification — draft, not calibrated

## Conventions
`C[i,j]` counts directed synapses from presynaptic neuron i to postsynaptic neuron j in this project. A reference source may use the transpose; adapt explicitly. Distinguish multiplicity, binary adjacency and signed synaptic efficacy. Use explicit physical units for distances, times, rates and weights.

## Candidate baseline
Recurrent excitatory/inhibitory LIF network with fixed synaptic weights and homeostatic E→E structural plasticity, as motivated by Gallinaro et al. (2022). Calcium/activity estimate and axonal/dendritic element growth, integer conversion, deletion, matching, update order and bounds must be extracted from the paper AND pinned reference code. Do not infer missing numerical parameters. Verify the inhibitory configuration, external input, delays and all simulator conventions.

## Spatial extension
Proposed 2D sheet with periodic minimum-image distances; 3D or nonperiodic boundaries only as explicitly configured alternatives. Proposed Gaussian affinity K(d) = exp(-d²/(2 sigma²)); verify FastSP's exact parameterisation before use. A uniform kernel is a distinct explicit control. Keep sigma fixed during each learning protocol unless kernel changes are the research variable.

For source-conditioned selection with free dendritic counts d_j, the candidate conditional probability is proportional to d_j K(distance(i,j)), normalised over eligible targets. This is NOT a specification of the actual global FastSP matching law. Verify selection order, competition/depletion, allowed multapses, autapses, integer element accounting, RNG and deletion policy. Do not claim equivalence of different matching algorithms based on the kernel alone.

Geometry summary G_AB = mean K(distance(i,j)) over eligible ordered pairs i in A, j in B. Record same-neuron exclusion and denominators. G_AB is a descriptive affinity, not a sufficient statistic for learning.

## Protocol phases
Initialisation → baseline equilibration → baseline checkpoint/recall → training → recovery → post-training checkpoint → frozen independent recall branches → optional retention or retraining. Each phase has an explicit duration, stimuli and SP state. Baseline acceptance criteria must be fixed in the experiment protocol.

## Endpoints
- Structural: directed synapses per eligible pair (multiplicity explicit), within/between ensemble counts, baseline-corrected changes, distance distributions, turnover.
- Functional: fixed-window baseline-corrected rate of target neurons under cue; use same cue in pre/post checkpoints and unpaired controls; record unintended targets.
- Pattern completion: activity of uncued members, separate from downstream association retrieval. Compare nonmember activation and baseline.
- Retention: absolute association change and, only for reliably nonzero initial strength, fractional change.

All growth constants, sizes, density, stimulus amplitude, timing, weights, RNG policy, tolerances and simulator version are TBD until recorded in an approved configuration. Hypotheses must not be encoded as expected test outcomes for novel experiments.

# E1 Stimulus correlation length and synaptogenesis width

Status: proposed draft. Depends on E000 and spatial matcher qualification. Candidate settings require review before a production sweep.

## Question

How do the spatial correlation of stimulus labels and the range of synaptogenesis interact to determine learning-induced connectivity and selective associative recall? Cross the two scales independently. An approximate dependence on their ratio, an interior optimum in learned gain, and separate effects of each absolute scale are testable outcomes.

## Generate and measure representational geometry

Keep excitatory and inhibitory positions and tissue density fixed across conditions within a network block. Change excitatory stimulus labels only. Generate a field per label by smoothing periodic white noise with a wrapped Gaussian of standard deviation `ell_field/sqrt(2)`. Reuse the underlying noise across smoothing lengths within a block and generate fresh noise in independent blocks. Use balanced competitive assignment to give each of the eight E1 labels exactly 500 excitatory members at the reference size, with zero neuronal overlap and an unlabeled background. Record the allocation algorithm and seed. For the zero-length condition, sample labels randomly with the same counts and disjointness.

Keep the generator input `ell_field` and the realized membership scale `ell_label` separate. Save the radial autocorrelation of each binary label under minimum-image distances. A candidate Gaussian-equivalent width is the first 1/e crossing distance of the resolved positive short-range autocorrelation divided by sqrt(2). Retain the crossing distance as well as the width. Qualify the distance bins and estimator using synthetic layouts before analysis. Flag unresolved crossings and retain the full curve. Report patch sizes and the within- and between-label affinities, so labels with similar autocorrelation scales can still be compared for differences in intermingling.

Generate a geometry-only block from the repository root with a Python environment containing NumPy.

```bash
python experiments/e1-correlation-sweep/generate_layouts.py results/e1/geometry-seed13 --seed 13
```

The output contains coordinates and five label maps in `layouts.npz` and radial pair counts, Gaussian-equivalent widths, kernel affinities, and effective partner counts in `geometry.json`. Labels are zero indexed, with -1 for unassigned excitatory neurons. All five maps share the same coordinates. Repeat with independent seeds to assess layout variability before qualifying spatial simulation parameters. Use `--ensembles 1 --members 1000` for the single-assembly geometry at the default network size.

## Candidate crossed design

Use the following finite design as a screening grid, with both axes in units of sheet side length L.

| Factor | Candidate levels |
| --- | --- |
| Stimulus field length ell_field/L | 0, 1/32, 1/16, 1/8, 1/4 |
| Physical synaptogenesis width sigma/L | 1/16, 1/8, 1/4 |

This gives 15 finite cells. For example, nominal ell_field/sigma = 1/2 is replicated by (ell_field/L, sigma/L) = (1/32, 1/16), (1/16, 1/8) and (1/8, 1/4). Use the measured membership lengths to assess whether the realized ratios also match. If they differ, compare the fitted response surface or calibrate field widths on independent layouts to generate overlapping realized ratios.

Use the same exact spatial matcher for the finite widths and broad Gaussian control. The model uses exp(-d²/(2 sigma²)) with periodic minimum-image distance and no hard cutoff. The backend's exp(-d²/sigma_NEST²) convention requires sigma_NEST = sqrt(2) sigma. Read back the active settings. Keep the native nonspatial E000 condition as the replication anchor. Hold kernel width fixed through equilibration, training and retention within each trajectory.

## Staging and controls

1. **Check the geometry locally.** Generate the full label grid without running training. Verify periodicity, disjointness and exact counts, inspect the realized autocorrelations, and check how many eligible neighbors each kernel effectively weights. Treat lengths near the neuron spacing or approaching the sheet size as potentially unresolved or affected by the finite domain. Lock the grid and rejection rules before examining learning.
2. **Qualify the spatial baseline.** At each candidate width, verify firing rates, global E→E mean degree, element availability, turnover and static projections. Record total wall time, memory and graph output size on representative finite-width runs before budgeting the sweep. Hold neuron and growth parameters fixed across widths. Record baseline structural differences and their uncertainty. A width that fails baseline qualification is documented separately from a width that supports baseline activity and shows little learning.
3. **Calibrate within-assembly formation.** Use a single 10%-size assembly and a time-matched no-training continuation for a sparse set of qualified cells spanning low, intermediate and high ratios, including a repeated ratio. Match the E000 stimulus dose for this calibration. Compare growth and rest phase endpoints to test the within-label affinity hypothesis directly.
4. **Test E1 associations.** Use the eight disjoint E1 ensembles and interleave A–B, C–D, E–F and G–H. For each layout and kernel, compare paired exposure with a shuffled schedule preserving per-label pulse count, dose, timing budget and number of active labels per slot. Audit the realized co-occurrence matrix. Balance or randomize designated pairs independently of geometric affinity. Include background-only trajectories at each width. Reuse an untrained trajectory across label maps within its network block only if label assignment leaves the underlying rest trajectory and random streams invariant. Reuse matched coordinates and static projections within each block and use fresh network and layout seeds across blocks.

## Endpoints and tests

Retain pretraining and rested post-training snapshots. Compute directed E→E contacts per eligible ordered pair with multiplicity. For the formation calibration, measure the trained-minus-untrained change in within-assembly density from the shared baseline. Report absolute pretraining and post-training density as well as the change.

Use identical pre/post cue doses and measurement windows. Run assembly-cue and blank branches with rewiring and synaptic-element growth frozen. For E1, measure each cue's response in the other seven ensembles and subtract the matched blank response. Within each network/layout block, compute the pre-to-post change in designated-pair response minus the change for other off-diagonal entries, then subtract the corresponding contrast for the shuffled arm. This is the primary functional association endpoint. Report both response matrices and the analogous structural change. Set the exact cue, rest and analysis windows during qualification.

For each label A, compute empirical same-label affinity H_A as the mean, over source neurons in A, of the fraction of total eligible excitatory kernel weight that goes to members of A. Exclude self-pairs. Compute H_AB the same way with members of B in the numerator, and retain the pairwise mean kernel affinity G_AB used in the original plan. H_A describes potential partners in the geometry. Synaptic-element availability and depletion can change realized matching. Under the idealized binary Gaussian covariance model, H_A rises with ell/sigma. The simple vacancy-enrichment model predicts an interior maximum for instantaneous gain at H = 1/(1+sqrt(q)) when the ratio q > 1 of available dendritic slots per stimulated neuron to slots per unstimulated neuron is fixed and the maximum is in the achievable range. Test this first against within-assembly formation and vacancy measurements. Evaluate the association endpoint separately using cross-label affinities.

Estimate the learning surface across absolute lengths and widths before testing a collapse onto ell_label/sigma. Compare cells at matched ratios with different absolute widths, including `sigma/L` and the width relative to the mean neuron spacing when interpreting residual differences. Reduce uncertainty at the independent network/layout block level. Treat all matrix cells and cue repeats from the same block as dependent. Use screening estimates to budget fresh blocks for confirmation. A null effect, a monotonic curve or failure to collapse are valid outcomes.

Reuse the single-assembly calibration graphs for the [E4 completion sweep](../e4-spatial-completion/PROTOCOL.md), which compares structural gain with the cue fraction needed for assembly-wide retrieval.

Open decisions include the qualified width and layout ranges, stimulation and recall windows, the number of independent blocks, baseline acceptance criteria, effect-size precision and compute budget.

## Small Hambach baseline and cue pilot

The [submission script](run_spatial_baseline.slurm) uses 800 excitatory and 200 inhibitory neurons and one 80-neuron label per map. Both tasks use geometry and simulation seed 13 and 10 simulated seconds of background-driven growth. One task uses sigma/L = 1/16 and replays maps with field length 0, L/16 and L/8. The other uses sigma/L = 1/8 and replays the zero-length and L/8 maps. This covers a zero-correlation control at each width, nominal ratio 1 at two widths and a higher ratio at the narrow width.

Each width grows a single graph with label-independent background drive. The runner then rebuilds that graph for blank and full-assembly cues with a 2 s frozen wash-in and a 1 s measurement window. It checks backend parameters and neuron positions at baseline, and compares static projections, every E→E contact, and synaptic-element state after each replay. Save firing rates and contact counts during growth, final recurrent distance quantiles and available elements, blank and cue spike counts, and blank-corrected rates for assembly members and the rest of the excitatory population.

These 10 s runs check connectivity and replay at small scale. The full baseline acceptance limits and durations remain open, and the pilot carries no training or completion endpoint. Compare degree and rate trajectories before selecting a duration for an equilibration run.

After transferring the code, submit from the project root on Hambach:

```bash
mkdir -p results/e1/slurm
sbatch --partition=hamstein --output="$PWD/results/e1/slurm/%x-%A_%a.log" \
  experiments/e1-correlation-sweep/run_spatial_baseline.slurm
```

Each task writes its generated geometry and pilot artifacts beneath `results/e1/spatial-baseline-JOB_ID/width-TASK_ID/`. The task manifest records the backend binary hash and the source revision supplied by the submission script.

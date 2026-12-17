# E4 Formation and spatial pattern completion

Status: proposed draft. Depends on the [single-assembly formation calibration](../e1-correlation-sweep/PROTOCOL.md). Cue fractions and response criteria are candidates for qualification.

## Question

Do the spatial conditions that give the largest gain in within-assembly connectivity also let the network retrieve the entire assembly from the smallest partial cue?

A narrow kernel could build strong local recurrence while leaving distant parts of an assembly weakly linked. In that case a compact cue would activate nearby members, and a dispersed cue could recruit more of the assembly at the same dose. Other possible outcomes include stronger formation and better completion together, or a spatial effect on cue placement without a measurable difference in overall completion.

## Matched formation and recall

- Start with one trained assembly on the uniform periodic sheet. Select qualified low, intermediate and high membership-scale-to-kernel-width ratios from E1, including a repeated ratio at a different absolute scale where feasible. Hold ensemble size, training exposure and network parameters fixed. Use independent network/layout blocks, with the trained and background-only trajectories matched within each block.
- Report the within-assembly contacts per eligible directed pair at baseline and after rest, counting multiplicity. The formation endpoint is the gain from baseline in the trained arm minus the same change in the background-only arm. Retain the absolute post-training density and counts within and between prespecified spatial regions.
- Reuse the pretraining and rested post-training graphs. Start each recall branch with the same frozen warm-up. Disable structural rewiring and element growth. Compare blank trials and partial cues on the same saved graph, with matching cue masks and randomization in the pretraining, trained and background-only graphs.
- Start the cue screen at 20% and 50%, then add 10%, 30% and 75% to bracket the transition. Compare random, compact and dispersed masks at each fraction, keeping the number of cued neurons, per-neuron drive and cue duration identical. For fragmented assemblies, add a single-cluster cue where enough cells are present. Use multiple placements for compact and dispersed cues with prespecified rules on the torus. Blank trials establish the zero-cue reference. A full cue can check stimulus delivery.
- Score the responses of uncued assembly members and distance-matched nonmembers. Report response by region and latency from cue onset. Use regions defined from layout before inspecting any firing results. A mask that leaves too few uncued members in a required region cannot establish completion at that fraction.

## Completion threshold and trade-off

Plot the blank-corrected response of uncued members and the fraction of assembly regions recruited against the percentage directly stimulated. Define region recruitment using a prespecified local response criterion in a fixed post-cue window. Define whole-assembly completion by coverage of the planned regions, including regions away from the cue, with a prespecified bound on nonmember activation. Calibrate response thresholds and minimum uncued counts on qualification data and lock them before comparing geometries.

Estimate the lowest tested cue fraction meeting the completion criterion for each layout and cue geometry, with repeatability across masks and sustained completion at the next tested dose when available. Report the bracket from the tested fractions. If the criterion is still unmet at the highest evaluable fraction, report that bound. Preserve the full curves so partial or nonmonotone responses remain visible.

Plot formation gain against completion threshold for each network/layout block, with separate curves for compact and dispersed cues. Compare pretraining and untrained responses to identify completion attributable to learned wiring. Compare conditions with similar total post-training connectivity to see whether between-region contacts explain additional differences in completion. Summarize uncertainty across independent blocks. Cue placements, neurons and regions are repeated measurements within a block.

The pilot needs a qualified spatial runner, selected E1 cells, approved recall criteria, and measured replay cost. Reusing the formation graphs makes the cue-fraction sweep a set of recall branches from each network.

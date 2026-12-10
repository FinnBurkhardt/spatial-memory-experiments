# Research context

## Objective
Determine how spatial organisation and anatomical constraints regulate the acquisition, specificity, persistence and interaction of memories encoded through homeostatic synaptic rewiring. The broader question is whether geometry provides an inductive bias for structural learning.

## Evidence and scope
Gallinaro et al. (2022) provide the non-spatial baseline for homeostatic engrams and association. Kaster et al. (2024, including corrigendum) provide a spatial precedent. See LITERATURE.md for provenance. FastSP is a candidate exact distance-dependent backend; its actual API and matching semantics must be verified. No claim about its effect on memory dynamics has been established here.

## Candidate hypotheses (not results)
- Intermingling disjoint representations may improve flexible association across arbitrary feature pairs; segregation may suppress unwanted cross-talk. Neither effect is assumed.
- Geometry beyond mean pairwise kernel affinity may affect recall, because connections can concentrate at interfaces or within microclusters.
- Spatially separated cue fragments may change pattern completion at fixed cue size.
- Spatial constraints may redistribute competition for synaptic elements, affecting memory interference and lifetime.
- Sequentially activated, non-overlapping ensembles may link via overlapping regrowth windows.

## Proposed experiment order

The list below preserves the numbering from the scaffold draft. See the [experiment plan](../docs/spatial-memory-experiment-plan.md) for the original programme IDs. The [four-ensemble spatial congruence draft](../experiments/spatial-congruence/PROTOCOL.md) has a descriptive directory name to avoid an ID collision.
E000: reproduce Gallinaro baseline (single engram, recall, association, pattern completion as separately scoped milestones).
E001: spatial congruence versus temporal pairing; kernel length scale sweep.
E002: salt-and-pepper, microclustered, compact and modular representations; quantify geometry and match confounds.
E003: spatial cue geometry and pattern completion.
E004: shared-representation interference and retention.
E005: memory linking without neuronal overlap; vary delay.
E006: temporal association window; directionality.
E007: memory lifetime and geometric predictors.
E008 (optional): Kaster reproduction and exact-versus-approximate sampling with matched semantics.

Publication placement is open. Do not frame the project as proving another paper wrong. Test its claims against predeclared criteria and report agreement and disagreement symmetrically.

# Validation policy

## Gate 1: deterministic components
Test geometry (periodicity, distance symmetry, ensemble counts and overlap), schedules, units, configuration and metrics on tiny hand-computable examples. Check directed indexing and multiplicity. Test seed routing and run manifest creation.

## Gate 2: structural plasticity backend
Verify kernel convention; compare small cases to an independent reference with the same matching law. Check eligible pairs, forbidden autapses if configured, element conservation/accounting, nonnegative counts, multapse policy and depletion. Use suitable distributional tests or confidence bounds with predeclared tolerances; do not require identical sampled graphs from different algorithms unless RNG equivalence is promised. Check cross-thread/rank reproducibility only to the backend's stated contract.

## Gate 3: reference network
Confirm E/I firing-rate distributions, activity homeostasis, connectivity and absence of pathological dynamics; reproduce selected reference measurements using pinned code and comparable parameters. Predefine numerical tolerances or qualitative criteria from the reference, not observed extension outcomes.

## Gate 4: experiment validity
Require matched exposure, ensemble size, baseline and relevant spatial confounds, explicit controls (uniform kernel, untrained/unpaired/shuffled as appropriate), independent runs, frozen recall from a shared checkpoint, and a predeclared metric. Report failed and excluded runs with reasons; treat failed learning as data unless a predeclared technical exclusion applies.

## Gate 5: inference and reproduction
Use run-level independent units or justified hierarchical methods. Report effect size and uncertainty; account for comparisons and dependence. Separate exploratory from confirmatory analysis. Regenerate figures from immutable raw data and versioned analysis. Record commands actually executed and any untested assumptions.

Status labels: proposed / implemented / smoke-tested / validated / replicated / blocked. A passing unit test or a plausible plot is not a scientific replication.

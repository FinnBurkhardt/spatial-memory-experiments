# E001 — Geometry versus temporal pairing
Status: proposed; revision 0.1. Depends on E000.

Question: does spatial proximity constrain which temporally paired ensembles become associated? Primary hypothesis: the difference between paired and unpaired functional recall depends on distance relative to kernel scale. Competing hypothesis: global network dynamics render spatial affinity insufficient or irrelevant over the tested regime.

Create four disjoint equal-sized ensembles A,B,C,D. Hold positions and membership fixed within a matched comparison. Arrange A near B and C near D. Compare interleaved congruent pairings (AB, CD) against incongruent pairings (AC, BD), unpaired exposure and a uniform-kernel control. Match per-ensemble stimulus duration, amplitude, number of presentations, and overall training time where possible. Record geometry, baseline connectivity and firing rates. Sweep distance/kernel ratio; hold sigma fixed inside each run. Include multiple independent layouts and seeds. Exact sizes and schedules TBD after E000.

Primary endpoint: for each source cue, change in target firing rate from matched pre-training recall to post-training recall, contrasted between paired targets and unpaired targets. Predefine cue/measurement windows and run-level aggregation before production. Also quantify direct connectivity changes, non-target responses, within-ensemble completion and growth/deletion counts. Do not equate readout activation with pattern completion.

Recall branches use a common checkpoint per training condition and frozen SP, with order-independent stimulus control. Pilot must pass baseline and backend validation gates. Report effect estimates and uncertainty by independent run; examine layout and baseline differences. No predetermined successful outcome.

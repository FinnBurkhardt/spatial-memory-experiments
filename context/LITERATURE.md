# Literature and reference implementations

## Primary sources
- Gallinaro JV, Rotter S (2018). Associative properties of structural plasticity based on firing rate homeostasis in recurrent neuronal networks. https://doi.org/10.1038/s41598-018-22077-3
- Gallinaro JV, Gašparović N, Rotter S (2022). Homeostatic control of synaptic rewiring in recurrent networks induces the formation of stable memory engrams. https://doi.org/10.1371/journal.pcbi.1009836 — primary baseline. Authors' code: https://github.com/juliavg/engram_structural_plasticity
- Kaster M, Czappa F, Butz-Ostendorf M, Wolf F (2024). Building a realistic, scalable memory model with independent engrams using a homeostatic mechanism. https://doi.org/10.3389/fninf.2024.1323203 — spatial precedent. Data: https://doi.org/10.5281/zenodo.8287234
- Kaster et al. (2024), corrigendum: https://doi.org/10.3389/fninf.2024.1461597 — corrects Figure 7, supplementary figure ordering and a missing minus sign in Eq. 5. Consult corrected article.
- Ringach et al. (2016). Spatial clustering of tuning in mouse primary visual cortex. https://doi.org/10.1038/ncomms12270 — motivates studying a continuum of clustering; does not establish an associative learning advantage.

## Open replication questions
Kaster section 2.4 reports a small KS p-value but interprets it as nonsignificant; the corrigendum above does not address that passage. Reanalyse raw data with an appropriate null and dependence structure before judging retrieval claims. Compare pattern completion endpoints only when definitions align. Distinguish spatial isolation from independent temporal pairing, and kernel changes from learning under fixed geometry. Audit actual code before attributing effects to approximate sampling.

## Source records to produce
For every implemented reference: DOI, section/figure/equation, source code path and immutable revision, parameter values with units, contradictions, and reproduction criterion. Distinguish paper statements, code behaviour and our interpretation. Record access failures. Store only legally shareable material in `literature/` or link to its source. No source code or data has been downloaded or pinned in this scaffold.

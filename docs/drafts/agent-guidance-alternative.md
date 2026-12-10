# Agent instructions — Spatial structural memory

> Archived guidance draft. The active instructions are in [AGENTS.md](../../AGENTS.md).

## Objective and authority
Develop a reliable, reusable research codebase for investigating how distance-dependent homeostatic structural plasticity shapes associative learning and memory.

Read `context/spatial-memory-experiment-plan.md` before scientific work. It is the authoritative project specification; distinguish its requirements from candidate parameters, pilot proposals and hypotheses. Read `context/STATUS.md` and `context/DECISIONS.md` when available. Consult `context/ARCHITECTURE.md`, `context/REFERENCES.md` and relevant skills as needed. Do not silently resolve conflicts between sources or approved decisions; report them and obtain approval for consequential scientific changes.

## Scientific integrity
- Reproduce and qualify the reference model before interpreting novel experiments. Distinguish replication, calibration, exploratory pilots and confirmation.
- Preserve the approved model, matching law, units, stimulation schedule, controls and endpoint definitions. Do not tune against desired results or change scientific assumptions silently.
- Treat every prediction as a hypothesis. Preserve negative results, failed runs and exclusion reasons. Never invent results, source details or successful tests.
- Count synaptic contacts with multiplicity; verify E→E-only rewiring, the active backend and kernel width, and periodic distances. Distinguish the native reference matcher from broad- and finite-Gaussian FastSP arms.
- In frozen recall, freeze rewiring AND element growth. Verify unchanged E→E contacts and element counts. Graph replay is not a full dynamical checkpoint; use the approved branching procedure for state-dependent questions.
- Use independent network/layout blocks for uncertainty estimates; do not treat dependent trials, synapses or matrix entries as independent replicates.

## Engineering principles
- Inspect the pinned reference code and existing FastSP helpers before implementing. Reuse verified functionality without changing FastSP upstream or copying the whole simulator.
- Separate model construction, geometry, stimulation, backend configuration, execution, recording, analysis and plotting. Experiments configure reusable components rather than duplicate them.
- Prefer simple, typed interfaces and explicit configuration. Validate units, seed streams, eligibility rules and required fields; fail visibly on unsupported runtime capabilities.
- Keep analysis independent of simulation; regenerate figures from saved data without rerunning training.
- Add focused tests for new functionality and run relevant existing tests. Do not claim successful execution without observed evidence.
- Save resolved configurations, code and build identifiers, seeds, schedules, output references and run status. Never overwrite completed run data or silently omit failures.

## Autonomy and approval
- Proceed independently with routine implementation, refactoring, tests, local smoke runs and diagnosis within the approved scope.
- Propose and document changes to scientific protocols, model parameters outside approved calibration, metrics, backend semantics or statistical criteria before adopting them.
- Measure representative resource use before scaling. Obtain approval before expensive sweeps, remote HPC submissions, upstream changes or publication.
- If a result is unexpected, test implementation and measurement invariants first. If they hold, preserve the result and investigate competing explanations rather than forcing agreement with a hypothesis.

## Completion
For each substantial task, inspect the relevant context, specify acceptance criteria, implement the smallest coherent change and verify it. Report the changed files, commands actually executed, observed test results, assumptions and unresolved issues. Update STATUS for milestones/blockers and DECISIONS for consequential approved changes; do not duplicate the experimental plan.

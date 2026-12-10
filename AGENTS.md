# Agent instructions — SpatialEngrams

## Mission
Develop a reproducible computational neuroscience platform for studying how spatially constrained homeostatic structural plasticity shapes associative learning and memory. Scientific validity takes precedence over throughput or attractive results.

## Context routing
- Read `context/STATUS.md` and `context/DECISIONS.md` before substantive work.
- Scientific questions: `context/RESEARCH.md`; equations and conventions: `context/MODEL.md`.
- Existing evidence and replication sources: `context/LITERATURE.md`.
- Software and interfaces: `context/ARCHITECTURE.md`; verification: `context/VALIDATION.md`.
- Programme overview and original experiment IDs: [experiment plan](docs/spatial-memory-experiment-plan.md).
- Experiment-specific authority: `experiments/<id>/PROTOCOL.md` and its versioned configuration.
- Use relevant skills in `.agents/skills/`. Do not load unrelated papers or skills unnecessarily.

## Non-negotiable scientific rules
- Separate published facts, hypotheses, design decisions and measured results. Never invent results, citations, parameter values or successful tests.
- Do not silently change a model equation, sampler semantics, units, growth rule, stimulation schedule, primary endpoint or analysis criterion. Record proposed changes and seek maintainer approval for changes affecting an approved protocol.
- Treat every simulator output as unverified until tested. Preserve null and negative results. Never tune parameters or exclude seeds to obtain a preferred outcome.
- Replicate the reference model before extending it. Distinguish exact replication, adapted replication and novel experiments.
- Distance-dependent and distance-independent conditions must be explicit; do not conflate an exact sampling algorithm with biological realism.
- Recall trials should branch from a common checkpoint and freeze SP unless ongoing plasticity is the intentional manipulation. Log exceptions.
- Use independent simulation runs as the primary replication unit, not neurons, time bins or memories within a single run without accounting for dependence.

## Engineering rules
- Inspect existing interfaces before implementing. Prefer minimal composable changes and existing backend functionality over duplicate implementations.
- Keep network construction, geometry, stimulation, backend adapter, execution, metrics and plotting separate. Experiments configure reusable components, not copy them.
- Make units, seeds, defaults and numerical conventions explicit; validate configuration before simulation. Fail loudly on unsupported or missing parameters.
- Every run must preserve its resolved configuration, code and backend revision, RNG seeds, environment, status and raw-data references. Never overwrite completed runs.
- Add focused tests for new functionality and run relevant existing tests. Report commands and observed outcomes; if unable to execute, say so.
- Do not launch expensive or remote jobs, publish data, or modify FastSP upstream without explicit approval. Pilot locally first.
- Do not commit credentials, private paths, large outputs or unpublished external material without permission.

## Workflow and completion
1. Inspect relevant context, code and the task specification; identify uncertainties.
2. For nontrivial changes, state a short plan and acceptance criteria.
3. Implement and verify; keep unrelated changes out of the diff.
4. Report what changed, tests actually run, limitations and scientific implications.
5. Update STATUS for milestones/blockers and DECISIONS for approved scientific or architectural changes. Update other context only when its contents have materially changed.

Unknown values and unapproved proposals are not implicit permission to choose production defaults. Small reversible engineering decisions may be made and documented; consequential scientific choices require review.

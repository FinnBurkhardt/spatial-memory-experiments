# Proposed architecture (not implemented)

Prefer Python orchestration and analysis, with a pinned NEST/FastSP backend if compatibility is verified. No package manager, Python version, NEST version or cluster scheduler is assumed yet.

## Responsibilities
- `src/.../config`: typed configuration and validation; resolve defaults once.
- `geometry`: coordinates, ensemble labels, controlled layouts and affinity statistics; independent of simulator.
- `network`: build reference E/I network through backend adapter.
- `protocols`: phase schedules, stimulation, checkpoint and recall definitions.
- `backends`: translate model requests into actual supported simulator APIs; own version checks and unit conversions.
- `execution`: run lifecycle, seed derivation, manifests, checkpoint handling and output storage.
- `metrics`: pure functions on recorded data; no implicit training or simulation.
- `plotting`: deterministic plotting from analysis tables; no hidden metric transformations.
- `experiments/<id>`: protocol and configs, not duplicated simulator internals.

## Interfaces to establish first
Resolved config → network/geometry specification → backend execution → immutable raw results + manifest → derived tables → figures. Establish capability and semantics for saving/restoring connectivity, element state, neurons and RNG. If exact checkpoint restoration is impossible, document and validate a replay alternative; never label a partial restoration exact.

## Run layout (proposed)
`results/<experiment-id>/<run-id>/` holds manifest, resolved configuration, logs, raw artifacts and separately versioned analysis outputs. Run ID must be unique; retain failed attempts. Manifest: experiment/protocol revision, Git revision and dirty status, backend version, environment, all RNG seeds, thread/rank counts, input hashes, commands, timestamps, status, output schema and parent checkpoint.

No CLI commands are specified until implemented. Avoid abstraction layers without a concrete use case; implement one end-to-end reference experiment first.

# Spatial memory experiments

Experiments on how the spatial arrangement of excitatory representations affects associative learning, recall, and retention.

The [experiment plan](docs/spatial-memory-experiment-plan.md) describes the Gallinaro replication and the geometry pilot. The simulation requires a NEST build with `iaf_psc_delta` and exact FastSP spatial matching. The plan links to the NEST source revision used to design the experiments.

## Project navigation

- [Agent guidance](AGENTS.md)
- [Current status](context/STATUS.md) and [decision log](context/DECISIONS.md)
- [Gallinaro baseline protocol](experiments/e000-gallinaro-baseline/PROTOCOL.md)
- [Spatial congruence protocol draft](experiments/spatial-congruence/PROTOCOL.md)
- [Experiment design skill](.agents/skills/experiment-design/SKILL.md)

## E000 cluster benchmark

On a Linux compute node with the qualified PyNEST build active, run this from the repository root:

```bash
RUN="results/e000/cluster-benchmark-$(date -u +%Y%m%dT%H%M%SZ)"
python experiments/e000-gallinaro-baseline/run_benchmark.py "$RUN" \
  --duration-ms 1000 \
  --backend-revision 420f01de672170826f81475b34f23e10c8855edd
cat "$RUN/benchmark.json"
```

This runs one second of early growth from an empty E→E projection at the reference population sizes. It uses the smoke test's 1 ms delay and native nonspatial rewiring, with static indegrees scaled to 1,000 excitatory and 250 inhibitory inputs for the corresponding projections. The output includes separate setup, simulation and diagnostic timings, process peak RSS in KiB, and recorded spike and contact counts. The manifest includes the resolved settings and run status. Early growth measures resource use before the recurrent network fills in, so treat the timing and memory as initial measurements. A later benchmark at a representative recurrent degree is needed to budget the full replication. Pass `--small` for the 100-neuron check.

For a follow-up benchmark with growth before measurement, use a fresh run directory:

```bash
RUN="results/e000/post-growth-$(date -u +%Y%m%dT%H%M%SZ)"
python experiments/e000-gallinaro-baseline/run_benchmark.py "$RUN" \
  --warmup-ms 10000 --duration-ms 1000 --windows 3 \
  --backend-revision 420f01de672170826f81475b34f23e10c8855edd
cat "$RUN/benchmark.json"
```

Ten simulated seconds is a first profiling step. Compare the E/I rates and the starting and ending recurrent indegree across the three timed windows before using those timings as representative of a grown network. Structural plasticity remains enabled throughout. Spike recording starts after warm-up, and the reported process peak RSS covers construction, warm-up, observation and diagnostics. Pass `--small` for a 100-neuron check.

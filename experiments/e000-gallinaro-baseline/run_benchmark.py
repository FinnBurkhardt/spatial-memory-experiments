"""Measure E000 network construction, growth and timed observation on a single Linux process."""

import argparse
from datetime import datetime, timezone
import importlib.util
import math
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

from run_smoke import CONFIG, build_network, digest, write_json


def benchmark_config(small, duration_ms, warmup_ms=0, windows=1):
    if not math.isfinite(duration_ms) or duration_ms <= 0 or duration_ms % CONFIG["sp_update_ms"]:
        raise ValueError(f"--duration-ms must be a positive multiple of {CONFIG['sp_update_ms']:g}")
    if not math.isfinite(warmup_ms) or warmup_ms < 0 or warmup_ms % CONFIG["sp_update_ms"]:
        raise ValueError(f"--warmup-ms must be a nonnegative multiple of {CONFIG['sp_update_ms']:g}")
    if windows < 1:
        raise ValueError("--windows must be positive")
    exc, inh = (80, 20) if small else (10_000, 2_500)
    keys = ("growth_ms", "training_ms", "rest_ms", "recall_ms",
            "recall_branch", "training_multiplier", "cue_multiplier")
    return {
        **{key: value for key, value in CONFIG.items() if key not in keys},
        "n_excitatory": exc,
        "n_inhibitory": inh,
        "assembly_size": exc // 10,
        "static_indegrees": {"EI": exc // 10, "IX": inh // 10},
        "duration_ms": duration_ms,
        "warmup_ms": warmup_ms,
        "windows": windows,
    }


def measure(nest, config, seed):
    def record_populations(exc, inh):
        recorders = []
        for population in (exc, inh):
            recorder = nest.Create("spike_recorder", params={"start": config["warmup_ms"]})
            nest.Connect(population, recorder)
            recorders.append(recorder)
        return recorders

    start = time.perf_counter()
    exc, inh, _, _, (record_e, record_i) = build_network(
        nest, seed, config, before_devices=record_populations
    )
    setup_seconds = time.perf_counter() - start
    initial_ee = len(nest.GetConnections(synapse_model="ee_sp"))
    if initial_ee:
        raise RuntimeError("The initial E→E projection must be empty")

    warmup_seconds = 0.0
    if config["warmup_ms"]:
        start = time.perf_counter()
        remaining = config["warmup_ms"]
        interval = config.get("progress_ms") or remaining
        while remaining:
            step = min(interval, remaining)
            nest.Simulate(step)
            remaining -= step
            if config.get("progress_ms"):
                elapsed = time.perf_counter() - start
                print(f"Warm-up {config['warmup_ms'] - remaining:g}/{config['warmup_ms']:g} ms"
                      f" simulated, {elapsed:.1f} s wall, peak RSS "
                      f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} KiB", flush=True)
        warmup_seconds = time.perf_counter() - start
    window_start_ee = len(nest.GetConnections(synapse_model="ee_sp")) if config["warmup_ms"] else initial_ee

    samples = []
    simulation_seconds = 0.0
    diagnostics_seconds = 0.0
    window_sim_seconds = config["duration_ms"] / 1000
    population_sizes = {"excitatory": len(exc), "inhibitory": len(inh)}

    def rates(events, interval):
        return {name: count / (population_sizes[name] * interval)
                for name, count in events.items()}

    for index in range(config["windows"]):
        start = time.perf_counter()
        nest.Simulate(config["duration_ms"])
        elapsed = time.perf_counter() - start
        simulation_seconds += elapsed
        start = time.perf_counter()
        window_end_ee = len(nest.GetConnections(synapse_model="ee_sp"))
        events = {"excitatory": record_e.n_events, "inhibitory": record_i.n_events}
        samples.append({
            "window": index + 1,
            "start_simulated_ms": config["warmup_ms"] + index * config["duration_ms"],
            "simulation_wall_seconds": elapsed,
            "start_mean_ee_indegree": window_start_ee / len(exc),
            "end_mean_ee_indegree": window_end_ee / len(exc),
            "spike_counts": events,
            "mean_rate_hz": rates(events, window_sim_seconds),
        })
        window_start_ee = window_end_ee
        record_e.n_events = 0
        record_i.n_events = 0
        diagnostics_seconds += time.perf_counter() - start

    start = time.perf_counter()
    counts = {"ee_sp": window_end_ee}
    counts.update({model: len(nest.GetConnections(synapse_model=model))
                   for model in ("ei_fixed", "ix_fixed")})
    expected_static = {
        "ei_fixed": len(inh) * config["static_indegrees"]["EI"],
        "ix_fixed": (len(exc) + len(inh)) * config["static_indegrees"]["IX"],
    }
    if any(counts[model] != count for model, count in expected_static.items()):
        raise RuntimeError("A static projection has an unexpected contact count")
    simulated_seconds = window_sim_seconds * config["windows"]
    events = {name: sum(window["spike_counts"][name] for window in samples)
              for name in population_sizes}
    return {
        "simulated_seconds": simulated_seconds,
        "setup_wall_seconds": setup_seconds,
        "warmup_simulated_seconds": config["warmup_ms"] / 1000,
        "warmup_wall_seconds": warmup_seconds,
        "measurement_windows": samples,
        "simulation_wall_seconds": simulation_seconds,
        "diagnostics_wall_seconds": diagnostics_seconds + time.perf_counter() - start,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "initial_ee_contacts": initial_ee,
        "contacts": counts,
        "mean_ee_indegree": counts["ee_sp"] / len(exc),
        "spike_counts": events,
        "mean_rate_hz": rates(events, simulated_seconds),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for this attempt")
    parser.add_argument("--duration-ms", type=float, required=True, help="length of one timed window")
    parser.add_argument("--warmup-ms", type=float, default=0, help="untimed growth before recording")
    parser.add_argument("--progress-ms", type=int, default=0, help="warm-up logging interval, 0 disables")
    parser.add_argument("--windows", type=int, default=1, help="number of consecutive timed windows")
    parser.add_argument("--backend-revision", required=True, help="Git revision of the NEST build")
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--small", action="store_true", help="use 100 neurons for a local check")
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or not 0 < args.seed < 2**31:
        parser.error("Linux and a seed between 1 and 2**31 - 1 are required")
    try:
        config = benchmark_config(args.small, args.duration_ms, args.warmup_ms, args.windows)
    except ValueError as error:
        parser.error(str(error))

    if args.progress_ms < 0 or args.progress_ms % config["sp_update_ms"]:
        parser.error("--progress-ms must be zero or a positive multiple of the SP update interval")
    config["progress_ms"] = args.progress_ms

    directory = Path(__file__).resolve().parent

    def git(*args):
        return subprocess.check_output(["git", "-C", directory, *args], text=True).strip()

    manifest = {
        "experiment": "E000",
        "purpose": ("post_growth_resource_benchmark" if config["warmup_ms"]
                    else "early_growth_resource_benchmark"),
        "status": "running",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "repository_revision": git("rev-parse", "HEAD"),
        "worktree_dirty": bool(git("status", "--porcelain")),
        "source_sha256": {name: digest(directory / name)
                          for name in ("run_benchmark.py", "run_smoke.py", "PROTOCOL.md")},
        "backend_revision": args.backend_revision,
        "python": sys.version,
        "platform": platform.platform(),
        "seeds": {"nest": args.seed},
        "configuration": config,
        "command": sys.argv,
    }
    args.output.mkdir(parents=True, exist_ok=False)
    manifest_path = args.output / "manifest.json"
    write_json(manifest_path, manifest)
    wall_start = time.perf_counter()
    try:
        import nest
        import numpy

        manifest["numpy"] = numpy.__version__
        manifest["backend_build"] = nest.GetKernelStatus("build_info")
        manifest["backend_binary_sha256"] = digest(importlib.util.find_spec("nest.nestkernel_api").origin)
        if config["neuron_model"] not in nest.node_models:
            raise RuntimeError("The NEST build needs iaf_psc_delta")
        summary = measure(nest, config, args.seed)
        artifact = args.output / "benchmark.json"
        write_json(artifact, summary)
        manifest["artifacts"] = {artifact.name: digest(artifact)}
        manifest["status"] = "passed"
    except Exception as error:
        manifest.update(status="failed", error=str(error))
        raise
    finally:
        manifest["wall_seconds"] = time.perf_counter() - wall_start
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(manifest_path, manifest)


if __name__ == "__main__":
    main()

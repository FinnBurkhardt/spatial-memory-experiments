"""Measure E000 network construction and early growth on a single Linux process."""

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


def benchmark_config(small, duration_ms):
    if not math.isfinite(duration_ms) or duration_ms <= 0 or duration_ms % CONFIG["sp_update_ms"]:
        raise ValueError(f"--duration-ms must be a positive multiple of {CONFIG['sp_update_ms']:g}")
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
    }


def measure(nest, config, seed):
    def record_populations(exc, inh):
        recorders = []
        for population in (exc, inh):
            recorder = nest.Create("spike_recorder")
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

    start = time.perf_counter()
    nest.Simulate(config["duration_ms"])
    simulation_seconds = time.perf_counter() - start
    start = time.perf_counter()
    counts = {model: len(nest.GetConnections(synapse_model=model))
              for model in ("ee_sp", "ei_fixed", "ix_fixed")}
    expected_static = {
        "ei_fixed": len(inh) * config["static_indegrees"]["EI"],
        "ix_fixed": (len(exc) + len(inh)) * config["static_indegrees"]["IX"],
    }
    if any(counts[model] != count for model, count in expected_static.items()):
        raise RuntimeError("A static projection has an unexpected contact count")
    simulated_seconds = config["duration_ms"] / 1000
    events = {"excitatory": record_e.n_events, "inhibitory": record_i.n_events}
    return {
        "simulated_seconds": simulated_seconds,
        "setup_wall_seconds": setup_seconds,
        "simulation_wall_seconds": simulation_seconds,
        "diagnostics_wall_seconds": time.perf_counter() - start,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "initial_ee_contacts": initial_ee,
        "contacts": counts,
        "mean_ee_indegree": counts["ee_sp"] / len(exc),
        "spike_counts": events,
        "mean_rate_hz": {
            "excitatory": events["excitatory"] / (len(exc) * simulated_seconds),
            "inhibitory": events["inhibitory"] / (len(inh) * simulated_seconds),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for this attempt")
    parser.add_argument("--duration-ms", type=float, required=True)
    parser.add_argument("--backend-revision", required=True, help="Git revision of the NEST build")
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--small", action="store_true", help="use 100 neurons for a local check")
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or not 0 < args.seed < 2**31:
        parser.error("Linux and a seed between 1 and 2**31 - 1 are required")
    try:
        config = benchmark_config(args.small, args.duration_ms)
    except ValueError as error:
        parser.error(str(error))

    directory = Path(__file__).resolve().parent

    def git(*args):
        return subprocess.check_output(["git", "-C", directory, *args], text=True).strip()

    manifest = {
        "experiment": "E000",
        "purpose": "early_growth_resource_benchmark",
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

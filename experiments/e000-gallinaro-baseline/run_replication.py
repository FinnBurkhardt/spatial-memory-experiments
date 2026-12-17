"""Train one E000 arm or perform frozen readouts from its saved graphs."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

from replication_graph import file_hash, fingerprint, restore, snapshot
from run_benchmark import benchmark_config
from run_smoke import CONFIG, ELEMENTS, build_network, states, write_json


DIRECTORY = Path(__file__).resolve().parent


def configuration(small, threads=1):
    if threads < 1:
        raise ValueError("Electrical thread count must be positive")
    profile = "small" if small else "reference"
    schedule = json.loads((DIRECTORY / "replication_config.json").read_text())[profile]
    update_ms = CONFIG["sp_update_ms"]
    epochs = ("growth_ms", "training_ms", "rest_ms", "log_interval_ms",
              "recall_wash_in_ms", "recall_ms")
    if any(type(schedule[key]) is not int or schedule[key] <= 0 or schedule[key] % update_ms
           for key in epochs):
        raise ValueError(f"{profile} durations must be positive multiples of {update_ms} ms")
    cycles = schedule["readout_cycles"]
    if not cycles or cycles != sorted(set(cycles)) or cycles[0] != 0 or cycles[-1] != schedule["cycles"]:
        raise ValueError(f"{profile} readout cycles must include the baseline and final cycle in order")
    cfg = benchmark_config(small, schedule["log_interval_ms"])
    for key in ("duration_ms", "warmup_ms", "windows"):
        del cfg[key]
    return {**cfg, **schedule, "profile": profile, "training_multiplier": 1.05,
            "cue_multiplier": 1.05, "recall_mode": "frozen_graph_replay",
            "local_num_threads": threads}


def setup(nest, cfg, seed):
    def recorder(exc, inh):
        device = nest.Create("spike_recorder")
        nest.Connect(exc + inh, device)
        return device

    return build_network(nest, seed, cfg, before_devices=recorder, split_control=True)


def fixed_graphs(nest, exc, inh):
    return {"ei_fixed": fingerprint(nest, exc, "ei_fixed"),
            "ix_fixed": fingerprint(nest, inh, "ix_fixed")}


def observation(record, exc, inh, assembly_size, start_ms, end_ms):
    events = record.events
    times = events["times"]
    senders = events["senders"][(times > start_ms) & (times <= end_ms)]
    first_e, first_i = exc[0].tolist()[0], inh[0].tolist()[0]
    assembly = (senders >= first_e) & (senders < first_e + assembly_size)
    unrelated = (senders >= first_e + assembly_size) & (senders < first_e + 2 * assembly_size)
    counts = {
        "assembly": int(assembly.sum()),
        "unrelated": int(unrelated.sum()),
        "excitatory": int(((senders >= first_e) & (senders < first_i)).sum()),
        "inhibitory": int((senders >= first_i).sum()),
    }
    sizes = {"assembly": assembly_size, "unrelated": assembly_size,
             "excitatory": len(exc), "inhibitory": len(inh)}
    seconds = (end_ms - start_ms) / 1000
    return {"spike_counts": counts, "duration_ms": end_ms - start_ms,
            "mean_rate_hz": {key: counts[key] / (sizes[key] * seconds) for key in counts}}


def train(nest, cfg, seed, arm, output, manifest):
    exc, inh, assembly, drive, record = setup(nest, cfg, seed)
    size = len(assembly)
    unrelated = exc[size:2 * size]
    static = fixed_graphs(nest, exc, inh)
    checkpoints = {}
    progress = output / "training.jsonl"

    def phase(name, cycle, duration, multiplier=1.0):
        drive[0].rate = cfg["background_hz"] * multiplier
        for elapsed in range(0, duration, cfg["log_interval_ms"]):
            start = nest.biological_time
            clock = time.perf_counter()
            step = min(cfg["log_interval_ms"], duration - elapsed)
            nest.Simulate(float(step))
            row = {
                "phase": name, "cycle": cycle, "end_ms": nest.biological_time,
                "wall_seconds": time.perf_counter() - clock,
                **observation(record, exc, inh, size, start, nest.biological_time),
            }
            record.n_events = 0
            if elapsed + step == duration:
                row["ee_contacts"] = len(nest.GetConnections(synapse_model="ee_sp"))
                row["within_contacts_per_pair"] = {
                    key: len(nest.GetConnections(source=members, target=members, synapse_model="ee_sp"))
                    / (size * (size - 1))
                    for key, members in (("assembly", assembly), ("unrelated", unrelated))
                }
            with progress.open("a") as stream:
                stream.write(json.dumps(row) + "\n")
            print(f"{arm} cycle {cycle} {name}: {nest.biological_time:g} ms simulated"
                  f" ({row['wall_seconds']:.1f} wall seconds this interval)", flush=True)

    def save(cycle):
        if cycle in cfg["readout_cycles"]:
            name = f"ee-cycle-{cycle:02d}.npy"
            graph_sha = snapshot(nest, exc, output / name)
            checkpoints[str(cycle)] = {"path": name, "edge_sha256": graph_sha}

    phase("growth", 0, cfg["growth_ms"])
    save(0)
    for cycle in range(1, cfg["cycles"] + 1):
        phase("training", cycle, cfg["training_ms"], cfg["training_multiplier"] if arm == "trained" else 1.0)
        phase("rest", cycle, cfg["rest_ms"])
        save(cycle)
    if fixed_graphs(nest, exc, inh) != static:
        raise RuntimeError("Training changed a static projection")
    manifest["static_graphs"] = static
    manifest["checkpoints"] = checkpoints
    return [progress, *(output / entry["path"] for entry in checkpoints.values())]


def recall(nest, training_dir, source, output):
    cfg = source["configuration"]
    results = {}
    for cycle in cfg["readout_cycles"]:
        entry = source["checkpoints"][str(cycle)]
        path = training_dir / entry["path"]
        if file_hash(path) != source["artifacts"][entry["path"]]:
            raise RuntimeError(f"Checkpoint file hash mismatch for cycle {cycle}")
        branches = {}
        for branch, generator in (("blank", None), ("assembly_cue", 0), ("unrelated_cue", 1)):
            exc, inh, assembly, drive, record = setup(nest, cfg, source["seeds"]["nest"])
            nest.DisableStructuralPlasticity()
            exc.set({"synaptic_elements_param": {name: {"growth_rate": 0.0} for name in ELEMENTS}})
            restore(nest, path)
            before_elements = states(exc)
            nest.Simulate(float(cfg["recall_wash_in_ms"]))
            record.n_events = 0
            start = nest.biological_time
            if generator is not None:
                drive[generator].rate = cfg["background_hz"] * cfg["cue_multiplier"]
            nest.Simulate(float(cfg["recall_ms"]))
            branches[branch] = observation(record, exc, inh, len(assembly), start, nest.biological_time)
            if (states(exc) != before_elements
                    or fingerprint(nest, exc, "ee_sp") != entry["edge_sha256"]
                    or fixed_graphs(nest, exc, inh) != source["static_graphs"]):
                raise RuntimeError(f"Cycle {cycle} {branch}: replay graph or frozen elements differ")
            print(f"Cycle {cycle} {branch}: frozen recall verified", flush=True)
        results[str(cycle)] = branches
    path = output / "recall.json"
    write_json(path, results)
    return [path]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    training = commands.add_parser("train")
    training.add_argument("--small", action="store_true", help="100-neuron software check")
    training.add_argument("--threads", type=int, default=1, help="NEST electrical threads")
    training.add_argument("--arm", choices=("trained", "untrained"), required=True)
    training.add_argument("--seed", type=int, required=True)
    readout = commands.add_parser("recall")
    partial = commands.add_parser("partial-cue", help="measure recruitment from partial cues")
    partial.add_argument("--cycle", type=int, required=True, help="saved graph cycle")
    partial.add_argument("--percent", type=int, nargs="+", default=[10, 20, 30, 50, 75])
    partial.add_argument("--masks", type=int, default=3, help="nested random cue masks per fraction")
    for command in (readout, partial):
        command.add_argument("training_dir", type=Path)
        command.add_argument("--allow-rebuilt-backend", action="store_true",
                             help="allow a different binary with the same declared source revision")
    for command in (training, readout, partial):
        command.add_argument("output", type=Path)
        command.add_argument("--backend-revision", required=True)
    args = parser.parse_args()
    source = None
    if args.action == "train":
        if not 0 < args.seed < 2**31:
            parser.error("--seed must be positive and below 2**31")
        try:
            cfg = configuration(args.small, args.threads)
        except ValueError as error:
            parser.error(str(error))
        seed, arm = args.seed, args.arm
    else:
        source_path = args.training_dir / "manifest.json"
        source = json.loads(source_path.read_text())
        if (source.get("status"), source.get("action"), source.get("backend_revision")) != (
            "passed", "train", args.backend_revision
        ):
            parser.error("recall requires a completed training manifest from the supplied backend revision")
        cfg, seed, arm = source["configuration"], source["seeds"]["nest"], source["arm"]

    if args.action == "partial-cue":
        if str(args.cycle) not in source["checkpoints"]:
            parser.error("--cycle must identify a saved training graph")
        if args.masks < 1:
            parser.error("--masks must be positive")
        if len(set(args.percent)) != len(args.percent) or any(
            not 0 < (cfg["assembly_size"] * percent + 50) // 100 < cfg["assembly_size"]
            for percent in args.percent
        ):
            parser.error("--percent must specify distinct partial cue percentages")

    def git(*command):
        return subprocess.check_output(["git", "-C", DIRECTORY, *command], text=True).strip()

    manifest = {
        "experiment": "E000",
        "purpose": "adapted_replication",
        "action": args.action,
        "arm": arm,
        "configuration": cfg,
        "seeds": {"nest": seed},
        "backend_revision": args.backend_revision,
        "repository_revision": git("rev-parse", "HEAD"),
        "worktree_dirty": bool(git("status", "--porcelain")),
        "source_sha256": {name: file_hash(DIRECTORY / name) for name in (
            "run_replication.py", "replication_graph.py", "replication_config.json",
            "run_benchmark.py", "run_smoke.py", "PROTOCOL.md",
        )},
        "python": sys.version,
        "platform": platform.platform(),
        "command": sys.argv,
        "status": "running",
        "started_utc": datetime.now(timezone.utc).isoformat(),
    }
    if args.action == "partial-cue":
        manifest["partial_cue"] = {"cycle": args.cycle, "percent": args.percent,
                                   "masks": args.masks, "mask_seed": seed}
        manifest["source_sha256"]["partial_cue.py"] = file_hash(DIRECTORY / "partial_cue.py")
    if source:
        manifest["parent_manifest"] = {"path": str(source_path), "sha256": file_hash(source_path)}
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.output / "manifest.json"
    write_json(path, manifest)
    try:
        import nest
        import numpy

        manifest["numpy"] = numpy.__version__
        manifest["backend_build"] = nest.GetKernelStatus("build_info")
        digest = file_hash(Path(importlib.util.find_spec("nest.nestkernel_api").origin))
        manifest["backend_binary_sha256"] = digest
        if cfg["neuron_model"] not in nest.node_models:
            raise RuntimeError("The NEST build needs iaf_psc_delta")
        if source:
            training_digest = source["backend_binary_sha256"]
            manifest["training_backend_binary_sha256"] = training_digest
            manifest["replay_uses_rebuilt_backend"] = training_digest != digest
            if training_digest != digest and not args.allow_rebuilt_backend:
                raise RuntimeError("Recall requires the same NEST extension binary used for training")
            if training_digest != digest:
                print("Replaying on a rebuilt binary. Saved-graph verification remains active.", flush=True)
            if args.action == "partial-cue":
                from partial_cue import sweep

                files = sweep(nest, args.training_dir, source, args.output,
                              args.cycle, args.percent, args.masks)
            else:
                files = recall(nest, args.training_dir, source, args.output)
        else:
            files = train(nest, cfg, seed, arm, args.output, manifest)
        manifest["artifacts"] = {file.name: file_hash(file) for file in files}
        manifest["status"] = "passed"
    except Exception as error:
        manifest.update(status="failed", error=str(error))
        raise
    finally:
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(path, manifest)


if __name__ == "__main__":
    main()

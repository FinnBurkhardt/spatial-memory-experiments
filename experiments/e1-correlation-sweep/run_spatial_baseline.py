"""Grow one untrained spatial graph and replay cues for selected label maps."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

import numpy as np


DIRECTORY = Path(__file__).resolve().parent
REFERENCE = DIRECTORY.parent / "e000-gallinaro-baseline"
sys.path.insert(0, str(REFERENCE))

from replication_graph import file_hash, fingerprint, restore, snapshot
from run_replication import fixed_graphs
from run_smoke import CONFIG, ELEMENTS, build_network, states, write_json


def read_layouts(path, indices):
    with np.load(path, allow_pickle=False) as data:
        positions = (data["excitatory"], data["inhibitory"])
        maps, lengths = data["labels"], data["ell_field_over_L"]
    for population in positions:
        if (population.ndim != 2 or population.shape[1] != 2 or not len(population)
                or not np.isfinite(population).all() or np.any((population < 0) | (population >= 1))):
            raise ValueError("Both populations need finite, normalized 2D coordinates in [0, 1)")
    if maps.ndim != 2 or maps.shape != (len(lengths), len(positions[0])) or maps.dtype.kind != "i":
        raise ValueError("Label maps must index excitatory coordinates and match the field lengths")
    if len(set(indices)) != len(indices) or min(indices) < 0 or max(indices) >= len(maps):
        raise ValueError("Layout indices must be distinct and present in the input file")
    selected = [(index, float(lengths[index]), np.flatnonzero(maps[index] == 0)) for index in indices]
    sizes = {len(row[2]) for row in selected}
    if len(sizes) != 1 or not 1 < next(iter(sizes)) < len(positions[0]):
        raise ValueError("Selected label-zero ensembles need the same size and a nonempty background")
    return positions, selected


def config_for(args, positions, selected):
    if (not np.isfinite(args.sigma) or args.sigma <= 0 or args.threads < 1
            or not 0 < args.seed < 2**31):
        raise ValueError("Use a positive finite kernel width, positive thread count and valid NEST seed")
    if args.growth_ms <= 0 or args.growth_ms % CONFIG["sp_update_ms"]:
        raise ValueError("Growth duration must be a positive multiple of the SP update interval")
    ne, ni = map(len, positions)
    return {
        **CONFIG,
        "n_excitatory": ne, "n_inhibitory": ni, "assembly_size": len(selected[0][2]),
        "static_indegrees": {"EI": max(1, ne // 10), "IX": max(1, ni // 10)},
        "growth_ms": args.growth_ms, "recall_wash_in_ms": 2000, "recall_ms": 1000,
        "use_gaussian_kernel": True, "spatial_matching_algorithm": "windowed_plackett_luce",
        "spatial_preference_sampler": "exact",
        "sigma_over_L": args.sigma, "gaussian_kernel_sigma": float(np.sqrt(2) * args.sigma),
        "local_num_threads": args.threads, "recall_branch": "frozen_graph_replay",
    }


def setup(nest, cfg, positions, seed):
    def record_populations(exc, inh):
        recorder = nest.Create("spike_recorder")
        nest.Connect(exc, recorder)
        nest.Connect(inh, recorder)
        return recorder

    exc, inh, _, _, recorder = build_network(
        nest, seed, cfg, before_devices=record_populations, spatial_positions=positions
    )
    return exc, inh, recorder


def spike_counts(record, ne, ni, start, end):
    events = record.events
    mask = (events["times"] > start) & (events["times"] <= end)
    ids = np.asarray(events["senders"][mask], dtype=np.int64)
    return np.bincount(ids - 1, minlength=ne + ni)


def recall_summary(blank, cue, members, ne, seconds):
    mask = np.zeros(ne, dtype=bool)
    mask[members] = True
    change = (cue[:ne] - blank[:ne]) / seconds
    return {
        "assembly_rate_gain_hz": float(change[mask].mean()),
        "outside_exc_rate_gain_hz": float(change[~mask].mean()),
        "inhibitory_rate_gain_hz": float((cue[ne:] - blank[ne:]).mean() / seconds),
    }


def run(nest, args, cfg, positions, selected, manifest):
    ne, ni = cfg["n_excitatory"], cfg["n_inhibitory"]
    exc, inh, record = setup(nest, cfg, positions, args.seed)
    active = {key: nest.GetKernelStatus(key) for key in (
        "spatial_matching_algorithm", "spatial_preference_sampler", "spatial_kernel", "spatial_kernel_scale"
    )}
    if (active["spatial_matching_algorithm"] != cfg["spatial_matching_algorithm"]
            or active["spatial_preference_sampler"] != "exact" or active["spatial_kernel"] != "gaussian"
            or not np.isclose(active["spatial_kernel_scale"], cfg["gaussian_kernel_sigma"])):
        raise RuntimeError(f"Spatial backend readback differs from requested settings: {active}")
    manifest["backend_readback"] = active
    for population, coordinates in zip((exc, inh), positions, strict=True):
        if not np.allclose(nest.GetPosition(population), coordinates - 0.5):
            raise RuntimeError("NEST position readback differs from the saved coordinates")
    static = fixed_graphs(nest, exc, inh)
    log = args.output / "baseline.jsonl"
    for elapsed in range(0, cfg["growth_ms"], 1000):
        start = nest.biological_time
        step = min(1000, cfg["growth_ms"] - elapsed)
        wall = time.perf_counter()
        nest.Simulate(float(step))
        counts = spike_counts(record, ne, ni, start, nest.biological_time)
        record.n_events = 0
        row = {
            "end_ms": nest.biological_time,
            "wall_seconds": time.perf_counter() - wall,
            "mean_rate_hz": {"excitatory": float(counts[:ne].mean() * 1000 / step),
                             "inhibitory": float(counts[ne:].mean() * 1000 / step)},
            "ee_contacts": len(nest.GetConnections(synapse_model="ee_sp")),
        }
        with log.open("a") as stream:
            stream.write(json.dumps(row) + "\n")
        print(f"Growth {row['end_ms']:g} ms, {row['ee_contacts']} E→E contacts", flush=True)
    if not row["ee_contacts"] or fixed_graphs(nest, exc, inh) != static:
        raise RuntimeError("Baseline failed to grow E→E contacts or changed a static projection")
    graph = args.output / "ee-baseline.npy"
    signature = snapshot(nest, exc, graph)
    edges = np.load(graph, mmap_mode="r", allow_pickle=False)
    if (edges.min() < 1 or edges.max() > ne or np.any(edges[:, 0] == edges[:, 1])):
        raise RuntimeError("Spatial E→E graph contains an ineligible contact")
    delta = positions[0][edges[:, 0] - 1] - positions[0][edges[:, 1] - 1]
    delta -= np.rint(delta)
    distances = np.linalg.norm(delta, axis=1)
    final = dict(row, mean_ee_indegree=len(edges) / ne,
                 ee_distance_quantiles_over_L=np.quantile(distances, [0.1, 0.5, 0.9]).tolist())
    elements = states(exc)
    final["elements"] = {}
    for name in ELEMENTS:
        vacancy = np.array([np.floor(node[name]["z"]) - node[name]["z_connected"] for node in elements])
        final["elements"][name] = {
            "mean_available_slots": float(np.maximum(vacancy, 0).mean()),
            "mean_missing_slots": float(np.maximum(-vacancy, 0).mean()),
        }
    del edges, distances, delta

    def trial(members):
        exc, inh, record = setup(nest, cfg, positions, args.seed)
        nest.DisableStructuralPlasticity()
        exc.set({"synaptic_elements_param": {name: {"growth_rate": 0.0} for name in ELEMENTS}})
        restore(nest, graph)
        before = states(exc)
        extra = nest.Create("poisson_generator", params={"rate": 0.0})
        if len(members):
            nest.Connect(extra, exc[members.tolist()],
                         syn_spec={"weight": cfg["weight_mv"], "delay": cfg["delay_ms"]})
        nest.Simulate(float(cfg["recall_wash_in_ms"]))
        record.n_events = 0
        start = nest.biological_time
        if len(members):
            extra.rate = cfg["background_hz"] * (cfg["cue_multiplier"] - 1)
        nest.Simulate(float(cfg["recall_ms"]))
        counts = spike_counts(record, ne, ni, start, nest.biological_time)
        if (states(exc) != before or fingerprint(nest, exc, "ee_sp") != signature
                or fixed_graphs(nest, exc, inh) != static):
            raise RuntimeError("Frozen replay differs from the saved graph or element state")
        return counts

    blank = trial([])
    readouts = []
    for index, length, members in selected:
        cue = trial(members)
        readouts.append({
            "layout_index": index, "ell_field_over_L": length, "assembly_indices": members.tolist(),
            "spike_counts": cue.tolist(), **recall_summary(blank, cue, members, ne, cfg["recall_ms"] / 1000),
        })
        print(f"Layout {index}: frozen cue replay verified", flush=True)
    summary = args.output / "summary.json"
    write_json(summary, {"baseline": final, "blank_spike_counts": blank.tolist(), "readouts": readouts,
                         "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                         "window_ms": cfg["recall_ms"]})
    manifest.update(static_graphs=static, baseline_edge_sha256=signature)
    return log, graph, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layouts", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--layout-index", type=int, nargs="+", required=True)
    parser.add_argument("--sigma", type=float, required=True, help="physical width in units of L")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--backend-revision", required=True)
    parser.add_argument("--growth-ms", type=int, default=10_000)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    try:
        positions, selected = read_layouts(args.layouts, args.layout_index)
        cfg = config_for(args, positions, selected)
    except ValueError as error:
        parser.error(str(error))

    root = DIRECTORY.parents[1]
    revision = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    dirty = bool(subprocess.check_output(["git", "-C", root, "status", "--porcelain"], text=True).strip())
    manifest = {
        "experiment": "E1", "purpose": "spatial_baseline_and_frozen_replay_pilot", "status": "running",
        "configuration": cfg, "layout_indices": args.layout_index, "layout_sha256": file_hash(args.layouts),
        "seed": args.seed, "backend_revision": args.backend_revision, "repository_revision": revision,
        "worktree_dirty": dirty, "argv": sys.argv, "python": sys.version, "numpy": np.__version__,
        "platform": platform.platform(), "started_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": {p.name: file_hash(p) for p in (Path(__file__), DIRECTORY / "PROTOCOL.md",
                            *(REFERENCE / name for name in ("run_smoke.py", "run_replication.py", "replication_graph.py")))},
    }
    args.output.mkdir(parents=True, exist_ok=False)
    path = args.output / "manifest.json"
    write_json(path, manifest)
    try:
        import nest

        manifest["backend_build"] = nest.GetKernelStatus("build_info")
        manifest["backend_binary_sha256"] = file_hash(Path(importlib.util.find_spec("nest.nestkernel_api").origin))
        files = run(nest, args, cfg, positions, selected, manifest)
        manifest["artifacts"] = {p.name: file_hash(p) for p in files}
        manifest["status"] = "passed"
    except Exception as error:
        manifest.update(status="failed", error=str(error))
        raise
    finally:
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(path, manifest)


if __name__ == "__main__":
    main()

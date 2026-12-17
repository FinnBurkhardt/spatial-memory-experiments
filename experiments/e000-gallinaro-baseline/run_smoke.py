"""Exercise the small E000 software path with native nonspatial rewiring."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys

from smoke_metrics import summarize


CONFIG = {
    "n_excitatory": 80,
    "n_inhibitory": 20,
    "assembly_size": 8,
    "resolution_ms": 0.1,
    "sp_update_ms": 100.0,
    "growth_ms": 800.0,
    "training_ms": 400.0,
    "rest_ms": 400.0,
    "recall_ms": 200.0,
    "background_hz": 15000.0,
    "training_multiplier": 1.05,
    "cue_multiplier": 1.05,
    "static_indegrees": {"EI": 8, "IX": 2},
    "weight_mv": 0.1,
    "inhibition_ratio": 8.0,
    "delay_ms": 1.0,
    "neuron_model": "iaf_psc_delta",
    "neuron_parameters": {
        "C_m": 250.0, "tau_m": 20.0, "t_ref": 2.0, "E_L": 0.0,
        "V_reset": 10.0, "V_m": 0.0, "V_th": 20.0,
        "tau_Ca": 10000.0, "beta_Ca": 0.0001,
    },
    "elements": {
        "growth_curve": "linear", "z": 1.0, "growth_rate": 0.004,
        "eps": 0.008, "continuous": False,
    },
    "allow_autapses": False,
    "local_num_threads": 1,
    "use_gaussian_kernel": False,
    "spatial_matching_algorithm": "legacy",
    "spatial_preference_sampler": "exact",
    "recall_branch": "deterministic_prefix_rerun",
}
ELEMENTS = ("Axon_exc", "Den_exc")


def contacts(nest, model):
    import numpy as np

    edges = nest.GetConnections(synapse_model=model)
    if not len(edges):
        return []
    sources = np.atleast_1d(edges.source).tolist()
    targets = np.atleast_1d(edges.target).tolist()
    return sorted(zip(sources, targets))


def states(excitatory):
    return excitatory.get("synaptic_elements")


def build_network(nest, seed, cfg, before_devices=None, split_control=False, spatial_positions=None):
    nest.ResetKernel()
    nest.resolution = cfg["resolution_ms"]
    nest.local_num_threads = cfg["local_num_threads"]
    nest.rng_seed = seed
    nest.structural_plasticity_update_interval = cfg["sp_update_ms"]

    position_args = ({}, {})
    if spatial_positions is not None:
        position_args = tuple(
            {"positions": nest.spatial.free(pos=(coordinates - 0.5).tolist(),
                                            extent=[1.0, 1.0], edge_wrap=True)}
            for coordinates in spatial_positions
        )
    exc = nest.Create(cfg["neuron_model"], cfg["n_excitatory"], params={
        **cfg["neuron_parameters"],
        "synaptic_elements": {name: cfg["elements"].copy() for name in ELEMENTS},
    }, **position_args[0])
    inh = nest.Create(cfg["neuron_model"], cfg["n_inhibitory"], params=cfg["neuron_parameters"],
                      **position_args[1])
    all_neurons = (exc + inh if spatial_positions is None
                   else nest.NodeCollection(exc.tolist() + inh.tolist()))
    assembly = exc[:cfg["assembly_size"]]
    positive = {"weight": cfg["weight_mv"], "delay": cfg["delay_ms"]}
    negative = {**positive, "weight": -cfg["inhibition_ratio"] * cfg["weight_mv"]}
    for model, params in (("ee_sp", positive), ("ei_fixed", positive), ("ix_fixed", negative)):
        nest.CopyModel("static_synapse", model, params)
    nest.Connect(exc, inh, {
        "rule": "fixed_indegree", "indegree": cfg["static_indegrees"]["EI"],
        "allow_autapses": cfg["allow_autapses"],
    }, "ei_fixed")
    nest.Connect(inh, all_neurons, {
        "rule": "fixed_indegree", "indegree": cfg["static_indegrees"]["IX"],
        "allow_autapses": cfg["allow_autapses"],
    }, "ix_fixed")
    extra = before_devices(exc, inh) if before_devices else None
    size = cfg["assembly_size"]
    if spatial_positions is not None:
        drive = nest.Create("poisson_generator", params={"rate": cfg["background_hz"]})
        nest.Connect(drive, all_neurons, syn_spec=positive)
    else:
        drive = nest.Create("poisson_generator", 3 if split_control else 2, {"rate": cfg["background_hz"]})
        nest.Connect(drive[0], assembly, syn_spec=positive)
        if split_control:
            nest.Connect(drive[1], exc[size:2 * size], syn_spec=positive)
            nest.Connect(drive[2], exc[2 * size:] + inh, syn_spec=positive)
        else:
            nest.Connect(drive[1], exc[size:] + inh, syn_spec=positive)
    nest.structural_plasticity_synapses = {
        "ee": {
            "synapse_model": "ee_sp",
            "pre_synaptic_element": ELEMENTS[0],
            "post_synaptic_element": ELEMENTS[1],
            "allow_autapses": cfg["allow_autapses"],
        },
    }
    settings = {key: cfg[key] for key in (
        "use_gaussian_kernel", "spatial_matching_algorithm", "spatial_preference_sampler"
    )}
    if spatial_positions is not None:
        settings["gaussian_kernel_sigma"] = cfg["gaussian_kernel_sigma"]
        settings["max_distance"] = float("inf")
    nest.EnableStructuralPlasticity(**settings)
    return exc, inh, assembly, drive, extra


def run_branch(nest, seed, cue):
    cfg = CONFIG

    def setup_recording(exc, inh):
        static_before = [contacts(nest, model) for model in ("ei_fixed", "ix_fixed")]
        record = nest.Create("spike_recorder")
        nest.Connect(exc + inh, record)
        return static_before, record

    exc, inh, assembly, drive, (static_before, record) = build_network(
        nest, seed, cfg, before_devices=setup_recording
    )
    gids = set(exc.tolist())
    if contacts(nest, "ee_sp"):
        raise RuntimeError("The initial E→E projection must be empty")
    nest.Simulate(cfg["growth_ms"])
    grown = contacts(nest, "ee_sp")
    if not grown:
        raise RuntimeError("No E→E contacts formed during growth")

    drive[0].rate = cfg["background_hz"] * cfg["training_multiplier"]
    nest.Simulate(cfg["training_ms"])
    drive[0].rate = cfg["background_hz"]
    nest.Simulate(cfg["rest_ms"])
    trained = contacts(nest, "ee_sp")
    if any(source not in gids or target not in gids or source == target
           for source, target in grown + trained):
        raise RuntimeError("Rewiring produced an ineligible E→E contact")
    prefix = {
        "grown_ee": grown,
        "post_training_ee": trained,
        "elements": states(exc),
        "Vm": (exc + inh).V_m,
        "Ca": (exc + inh).Ca,
        "assembly": assembly.tolist(),
        "prefix_senders": record.events["senders"].tolist(),
        "prefix_times_ms": record.events["times"].tolist(),
    }

    nest.DisableStructuralPlasticity()
    exc.set({"synaptic_elements_param": {name: {"growth_rate": 0.0} for name in ELEMENTS}})
    before_elements = states(exc)
    recall_start = nest.biological_time
    if cue:
        drive[0].rate = cfg["background_hz"] * cfg["cue_multiplier"]
    nest.Simulate(cfg["recall_ms"])
    if contacts(nest, "ee_sp") != trained or states(exc) != before_elements:
        raise RuntimeError("Frozen recall changed E→E contacts or synaptic elements")
    if [contacts(nest, model) for model in ("ei_fixed", "ix_fixed")] != static_before:
        raise RuntimeError("A static projection changed")
    events = record.events
    recall_events = events["times"] > recall_start
    return prefix, {
        "senders": events["senders"][recall_events].tolist(),
        "times_ms": events["times"][recall_events].tolist(),
    }


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def main():
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for this attempt")
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--backend-revision", required=True, help="Git revision of the NEST build")
    args = parser.parse_args()
    if not 0 < args.seed < 2**31:
        parser.error("--seed must be positive and below 2**31")

    root = Path(__file__).resolve().parents[2]
    def git(*command):
        return subprocess.check_output(["git", "-C", root, *command], text=True).strip()

    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "experiment": "E000",
        "purpose": "software_smoke",
        "status": "running",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "repository_revision": git("rev-parse", "HEAD"),
        "worktree_dirty": bool(git("status", "--porcelain")),
        "source_sha256": {name: digest(Path(__file__).with_name(name))
                           for name in ("run_smoke.py", "smoke_metrics.py", "PROTOCOL.md")},
        "backend_revision": args.backend_revision,
        "python": sys.version,
        "platform": platform.platform(),
        "numpy": np.__version__,
        "seeds": {"nest": args.seed},
        "configuration": CONFIG,
        "command": sys.argv,
    }
    write_json(out / "manifest.json", manifest)
    try:
        import nest

        manifest["backend_build"] = nest.GetKernelStatus("build_info")
        binary = importlib.util.find_spec("nest.nestkernel_api")
        manifest["backend_binary_sha256"] = digest(binary.origin)
        if CONFIG["neuron_model"] not in nest.node_models:
            raise RuntimeError("The NEST build needs iaf_psc_delta")
        prefix, blank = run_branch(nest, args.seed, cue=False)
        cue_prefix, cue = run_branch(nest, args.seed, cue=True)
        if prefix != cue_prefix:
            raise RuntimeError("The recall branches did not reproduce the same training prefix")
        raw = {
            **prefix,
            "recall_ms": CONFIG["recall_ms"],
            "recall_senders": {"blank": blank["senders"], "cue": cue["senders"]},
            "recall_times_ms": {"blank": blank["times_ms"], "cue": cue["times_ms"]},
        }
        write_json(out / "observations.json", raw)
        write_json(out / "summary.json", summarize(raw))
        manifest["artifacts"] = {name: digest(out / name) for name in ("observations.json", "summary.json")}
        manifest["status"] = "passed"
    except Exception as error:
        manifest["status"] = "failed"
        manifest["error"] = str(error)
        raise
    finally:
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(out / "manifest.json", manifest)


if __name__ == "__main__":
    main()

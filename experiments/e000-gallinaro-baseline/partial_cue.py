"""Measure responses of uncued assembly members on a frozen saved graph."""

from statistics import median

from replication_graph import file_hash, fingerprint, restore
from run_replication import fixed_graphs, setup
from run_smoke import ELEMENTS, states, write_json


def cue_masks(size, percentages, replicates, seed):
    import numpy as np

    rng = np.random.default_rng(seed)
    for mask_id in range(replicates):
        order = rng.permutation(size)
        for percent in sorted(percentages):
            count = (size * percent + 50) // 100
            yield mask_id, percent, sorted(order[:count].tolist())


def member_response(blank_counts, cue_counts, cued, seconds):
    driven = set(cued)
    changes = [cue - blank for index, (blank, cue) in enumerate(zip(blank_counts, cue_counts, strict=True))
               if index not in driven]
    return {
        "uncued_count": len(changes),
        "uncued_mean_rate_gain_hz": sum(changes) / (len(changes) * seconds),
        "uncued_fraction_with_spike_gain": sum(change > 0 for change in changes) / len(changes),
    }


def sweep(nest, training_dir, source, output, cycle, percentages, masks):
    import numpy as np

    cfg = source["configuration"]
    seed = source["seeds"]["nest"]
    entry = source["checkpoints"][str(cycle)]
    path = training_dir / entry["path"]
    if file_hash(path) != source["artifacts"][entry["path"]]:
        raise RuntimeError(f"Checkpoint file hash mismatch for cycle {cycle}")

    def trial(cued):
        exc, inh, assembly, _, recorder = setup(nest, cfg, seed)
        nest.DisableStructuralPlasticity()
        exc.set({"synaptic_elements_param": {name: {"growth_rate": 0.0} for name in ELEMENTS}})
        restore(nest, path)
        before = states(exc)
        extra = nest.Create("poisson_generator", params={"rate": 0.0})
        if cued:
            nest.Connect(extra, assembly[cued], syn_spec={"weight": cfg["weight_mv"],
                                                         "delay": cfg["delay_ms"]})
        nest.Simulate(float(cfg["recall_wash_in_ms"]))
        recorder.n_events = 0
        start = nest.biological_time
        if cued:
            extra.rate = cfg["background_hz"] * (cfg["cue_multiplier"] - 1)
        nest.Simulate(float(cfg["recall_ms"]))
        events = recorder.events
        senders = events["senders"][(events["times"] > start) & (events["times"] <= nest.biological_time)]
        first = exc[0].tolist()[0]
        counts = np.bincount(np.asarray(senders, dtype=np.int64) - first, minlength=len(exc) + len(inh))
        size = len(assembly)
        if (states(exc) != before
                or fingerprint(nest, exc, "ee_sp") != entry["edge_sha256"]
                or fixed_graphs(nest, exc, inh) != source["static_graphs"]):
            raise RuntimeError("Partial cue replay graph or frozen elements differ")
        return {"assembly_spike_counts": counts[:size].tolist(),
                "outside_excitatory_spike_count": int(counts[size:len(exc)].sum())}

    blank = trial([])
    seconds = cfg["recall_ms"] / 1000
    size = cfg["assembly_size"]
    trials = []
    for mask_id, percent, cued in cue_masks(size, percentages, masks, seed):
        measured = trial(cued)
        scores = member_response(blank["assembly_spike_counts"], measured["assembly_spike_counts"],
                                 cued, seconds)
        trials.append({"mask": mask_id, "requested_percent": percent, "actual_percent": 100 * len(cued) / size,
                       "cued_assembly_indices": cued, **measured, **scores,
                       "outside_exc_rate_gain_hz": (measured["outside_excitatory_spike_count"]
                                                    - blank["outside_excitatory_spike_count"])
                       / ((cfg["n_excitatory"] - size) * seconds)})
        print(f"Cycle {cycle}, {percent}% cue, mask {mask_id + 1}: "
              f"uncued gain {scores['uncued_mean_rate_gain_hz']:.3f} Hz", flush=True)
    curve = []
    for percent in sorted(percentages):
        at_dose = [row for row in trials if row["requested_percent"] == percent]
        curve.append({
            "actual_percent": at_dose[0]["actual_percent"],
            **{metric: median(row[metric] for row in at_dose) for metric in (
                "uncued_mean_rate_gain_hz", "uncued_fraction_with_spike_gain", "outside_exc_rate_gain_hz"
            )},
        })
    candidate = next((point["actual_percent"] for point in curve
                      if point["uncued_fraction_with_spike_gain"] >= 0.9), None)
    artifact = output / "partial-cue.json"
    write_json(artifact, {"cycle": cycle, "window_ms": cfg["recall_ms"], "blank": blank, "trials": trials,
                          "median_curve": curve, "first_percent_with_90pct_uncued_gain": candidate})
    print(f"Cycle {cycle}: first tested percent with 90% uncued spike gain = {candidate}", flush=True)
    return [artifact]

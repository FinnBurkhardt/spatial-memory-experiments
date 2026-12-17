"""Generate and inspect the E1 candidate layouts without running NEST."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
import subprocess

import numpy as np


LENGTHS = (0, 1 / 32, 1 / 16, 1 / 8, 1 / 4)
WIDTHS = (1 / 16, 1 / 8, 1 / 4)
GRID_SIZE = 256
BINS = np.linspace(0, 0.5, 65)


def assign_labels(scores, members):
    """Assign the strongest remaining label preferences, subject to quotas."""
    neurons, count = scores.shape
    labels = np.full(neurons, -1, dtype=np.int16)
    remaining = np.full(count, members, dtype=int)
    for index in np.argsort(-scores, axis=None, kind="stable"):
        neuron, label = divmod(int(index), count)
        if labels[neuron] == -1 and remaining[label]:
            labels[neuron] = label
            remaining[label] -= 1
            if not remaining.any():
                return labels
    raise RuntimeError("Unable to allocate the requested ensemble sizes")


def field_layout(positions, spectrum, length, members):
    grid = spectrum.shape[-1]
    frequency = 2 * np.pi * np.fft.fftfreq(grid, d=1 / grid)
    wave_number_sq = frequency[:, None] ** 2 + frequency[None, :] ** 2
    # Smoothing white noise with width ell/sqrt(2) gives covariance width ell.
    fields = np.fft.ifft2(spectrum * np.exp(-length**2 * wave_number_sq / 4), axes=(-2, -1)).real
    fields -= fields.mean(axis=(-2, -1), keepdims=True)
    fields /= fields.std(axis=(-2, -1), keepdims=True)
    index = positions * grid
    lower = index.astype(int)
    fraction = index - lower
    scores = np.zeros((len(positions), len(fields)))
    for dx in (0, 1):
        for dy in (0, 1):
            weights = ((fraction[:, 0] if dx else 1 - fraction[:, 0])
                       * (fraction[:, 1] if dy else 1 - fraction[:, 1]))
            scores += fields[:, (lower[:, 0] + dx) % grid, (lower[:, 1] + dy) % grid].T * weights[:, None]
    return assign_labels(scores, members)


def generate(seed, excitatory_count, inhibitory_count, ensemble_count, members):
    position_seed, field_seed, random_seed = np.random.SeedSequence(seed).spawn(3)
    rng = np.random.default_rng(position_seed)
    exc = rng.random((excitatory_count, 2))
    inh = rng.random((inhibitory_count, 2))
    field_rng = np.random.default_rng(field_seed)
    spectrum = np.fft.fft2(field_rng.standard_normal((ensemble_count, GRID_SIZE, GRID_SIZE)), axes=(-2, -1))
    shuffled = np.random.default_rng(random_seed).permutation(excitatory_count)
    random_labels = np.full(excitatory_count, -1, dtype=np.int16)
    random_labels[shuffled[:ensemble_count * members]] = np.repeat(np.arange(ensemble_count), members)
    labels = [random_labels, *(field_layout(exc, spectrum, length, members) for length in LENGTHS[1:])]
    return exc, inh, np.stack(labels)


def minimum_image_squared(sources, targets):
    delta = sources[:, None, :] - targets[None, :, :]
    delta -= np.rint(delta)
    return np.einsum("ijk,ijk->ij", delta, delta)


def label_width(curve):
    """Gaussian-equivalent width from the first resolved 1/e crossing."""
    threshold = np.exp(-1)
    centers = (BINS[:-1] + BINS[1:]) / 2
    valid = np.flatnonzero(np.isfinite(curve))
    if not len(valid) or curve[valid[0]] <= threshold:
        return None
    for previous, current in zip(valid[:-1], valid[1:], strict=True):
        if curve[current] <= threshold:
            if current != previous + 1:
                return None
            crossing = np.interp(threshold, curve[[current, previous]], centers[[current, previous]])
            return float(crossing / np.sqrt(2))
    return None


def geometry_statistics(positions, labels, ensemble_count, members):
    neighbors = np.zeros((ensemble_count, len(BINS) - 1), dtype=np.int64)
    same = np.zeros_like(neighbors)
    kernel_total = np.zeros((len(WIDTHS), ensemble_count, ensemble_count))
    affinity = np.zeros_like(kernel_total)
    effective = np.zeros((len(WIDTHS), ensemble_count))
    eligible_pairs = members * (members - np.eye(ensemble_count))
    targets = [np.flatnonzero(labels == label) for label in range(ensemble_count)]
    for label, sources in enumerate(targets):
        for chunk in range(0, len(sources), 128):
            ids = sources[chunk:chunk + 128]
            distances_sq = minimum_image_squared(positions[ids], positions)
            distances_sq[np.arange(len(ids)), ids] = np.inf
            neighbors[label] += np.histogram(np.sqrt(distances_sq), bins=BINS)[0]
            same[label] += np.histogram(np.sqrt(distances_sq[:, sources]), bins=BINS)[0]
            for w, width in enumerate(WIDTHS):
                weights = np.exp(-distances_sq / (2 * width**2))
                norm = weights.sum(axis=1)
                effective[w, label] += ((norm**2) / np.square(weights).sum(axis=1)).sum()
                for other, members_other in enumerate(targets):
                    local = weights[:, members_other].sum(axis=1)
                    kernel_total[w, label, other] += local.sum()
                    affinity[w, label, other] += (local / norm).sum()
    expected = (members - 1) / (len(positions) - 1)
    conditional = np.divide(same, neighbors, out=np.full_like(same, np.nan, dtype=float), where=neighbors > 0)
    correlation = (conditional - expected) / (1 - expected)
    return {
        "ell_label_over_L": [label_width(row) for row in correlation],
        "binary_autocorrelation": [[float(v) if np.isfinite(v) else None for v in row] for row in correlation],
        "radial_pair_counts": neighbors.tolist(),
        "within_label_radial_pair_counts": same.tolist(),
        "kernel_widths": [{
            "sigma_over_L": width,
            "sigma_nest_over_L": width * np.sqrt(2),
            "mean_effective_e_candidates": (effective[w] / members).tolist(),
            "H_source_to_target_label": (affinity[w] / members).tolist(),
            "G_source_to_target_label": (kernel_total[w] / eligible_pairs).tolist(),
        } for w, width in enumerate(WIDTHS)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--excitatory", type=int, default=10_000)
    parser.add_argument("--inhibitory", type=int, default=2_500)
    parser.add_argument("--ensembles", type=int, default=8)
    parser.add_argument("--members", type=int, default=500)
    args = parser.parse_args()
    if (args.seed < 0 or args.inhibitory < 1 or not 1 <= args.ensembles <= 32768
            or args.members < 2 or args.ensembles * args.members >= args.excitatory):
        parser.error("Use a nonnegative seed, positive population sizes and disjoint ensembles with background.")
    directory = Path(__file__).resolve().parent

    def git(*command):
        return subprocess.check_output(["git", "-C", directory, *command], text=True).strip()

    manifest = {
        "status": "running",
        "seed": args.seed,
        "seed_streams": ["positions", "fields", "zero_length_labels"],
        "coordinate_units": "x/L and y/L",
        "n_excitatory": args.excitatory,
        "n_inhibitory": args.inhibitory,
        "ensembles": args.ensembles,
        "members": args.members,
        "ell_field_over_L": LENGTHS,
        "grid_size": GRID_SIZE,
        "radial_bin_edges_over_L": BINS.tolist(),
        "allocation": "stable descending field score, subject to disjoint labels and exact quotas",
        "repo_revision": git("rev-parse", "HEAD"),
        "worktree_dirty": bool(git("status", "--porcelain")),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    args.output.mkdir(parents=True, exist_ok=False)
    manifest_path = args.output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    try:
        exc, inh, layouts = generate(args.seed, args.excitatory, args.inhibitory, args.ensembles, args.members)
        arrays = args.output / "layouts.npz"
        np.savez(arrays, excitatory=exc, inhibitory=inh, labels=layouts, ell_field_over_L=LENGTHS)
        stats = args.output / "geometry.json"
        records = [{"ell_field_over_L": length, **geometry_statistics(exc, labels, args.ensembles, args.members)}
                   for length, labels in zip(LENGTHS, layouts, strict=True)]
        stats.write_text(json.dumps(records, indent=2, allow_nan=False) + "\n")
        manifest["artifacts"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (arrays, stats)}
        manifest["status"] = "passed"
    except Exception as error:
        manifest.update(status="failed", error=str(error))
        raise
    finally:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()

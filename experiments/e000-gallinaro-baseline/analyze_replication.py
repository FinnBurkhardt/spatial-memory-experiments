"""Report within-seed E000 contrasts from two training and two recall runs."""

import argparse
import json
from pathlib import Path

from replication_graph import file_hash


def read_run(directory, action, arm):
    path = directory / "manifest.json"
    manifest = json.loads(path.read_text())
    if (manifest["status"], manifest["action"], manifest["arm"]) != ("passed", action, arm):
        raise ValueError(f"{path} does not describe a completed {arm} {action} run")
    return manifest


def read_artifact(directory, manifest, name):
    path = directory / name
    if file_hash(path) != manifest["artifacts"][name]:
        raise ValueError(f"Artifact checksum mismatch for {path}")
    return path.read_text()


def differences(trained, untrained, cycle):
    def contrast(arm):
        training, recall = arm
        structural = (
            training[cycle]["within_contacts_per_pair"]["assembly"]
            - training[0]["within_contacts_per_pair"]["assembly"]
        )

        def functional(checkpoint, population):
            branches = recall[str(checkpoint)]
            return (branches["assembly_cue"]["mean_rate_hz"][population]
                    - branches["blank"]["mean_rate_hz"][population])

        return {
            "within_assembly_contacts_per_pair": structural,
            "cue_evoked_exc_rate_hz": functional(cycle, "excitatory") - functional(0, "excitatory"),
            "cue_evoked_assembly_rate_hz": functional(cycle, "assembly") - functional(0, "assembly"),
        }

    a, b = contrast(trained), contrast(untrained)
    return {key: a[key] - b[key] for key in a}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("trained", "trained_recall", "untrained", "untrained_recall"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pairs = {}
    reference = None
    for arm in ("trained", "untrained"):
        train_dir = getattr(args, arm)
        recall_dir = getattr(args, f"{arm}_recall")
        train = read_run(train_dir, "train", arm)
        recall = read_run(recall_dir, "recall", arm)
        if recall["parent_manifest"]["sha256"] != file_hash(train_dir / "manifest.json"):
            raise ValueError(f"{arm} recall did not use this training run")
        identity = (train["configuration"], train["seeds"], train["backend_revision"],
                    train["backend_binary_sha256"], train["source_sha256"], train["static_graphs"],
                    train["checkpoints"]["0"]["edge_sha256"])
        if reference is not None and identity != reference:
            raise ValueError("Training arms must share settings, seed, backend, source and baseline graphs")
        reference = identity
        rows = [json.loads(line) for line in read_artifact(train_dir, train, "training.jsonl").splitlines()]
        structural = {row["cycle"]: row for row in rows
                      if row["phase"] in ("growth", "rest") and "within_contacts_per_pair" in row}
        pairs[arm] = structural, json.loads(read_artifact(recall_dir, recall, "recall.json"))
    print(json.dumps({
        "seed": train["seeds"]["nest"],
        "trained_minus_untrained_change_from_cycle_0": {
            cycle: differences(pairs["trained"], pairs["untrained"], cycle)
            for cycle in train["configuration"]["readout_cycles"] if cycle
        },
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

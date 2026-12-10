"""Recompute the E000 smoke summary from its saved observations."""

import argparse
import json
from pathlib import Path


def summarize(raw):
    assembly = set(raw["assembly"])
    eligible_pairs = len(assembly) * (len(assembly) - 1)
    return {
        "grown_ee_contacts": len(raw["grown_ee"]),
        "post_training_ee_contacts": len(raw["post_training_ee"]),
        "post_training_assembly_contacts_per_pair": sum(
            source in assembly and target in assembly and source != target
            for source, target in raw["post_training_ee"]
        ) / eligible_pairs,
        "cue_assembly_rate_hz": sum(
            gid in assembly for gid in raw["recall_senders"]["cue"]
        ) / (len(assembly) * raw["recall_ms"] / 1000),
        "blank_assembly_rate_hz": sum(
            gid in assembly for gid in raw["recall_senders"]["blank"]
        ) / (len(assembly) * raw["recall_ms"] / 1000),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(json.loads(args.observations.read_text())), indent=2))

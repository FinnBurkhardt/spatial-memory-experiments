import unittest

from smoke_metrics import summarize


class SmokeMetricsTest(unittest.TestCase):
    def test_directed_contacts_with_multiplicity_and_cue_rates(self):
        raw = {
            "assembly": [1, 2],
            "recall_ms": 100,
            "grown_ee": [[1, 2]],
            "post_training_ee": [[1, 2], [1, 2], [2, 1], [1, 1], [3, 1]],
            "recall_senders": {"cue": [1, 2, 3, 2], "blank": [2, 3]},
        }
        self.assertEqual(summarize(raw), {
            "grown_ee_contacts": 1,
            "post_training_ee_contacts": 5,
            "post_training_assembly_contacts_per_pair": 1.5,
            "cue_assembly_rate_hz": 15,
            "blank_assembly_rate_hz": 5,
        })


if __name__ == "__main__":
    unittest.main()

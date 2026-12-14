import unittest

from analyze_replication import differences
from run_replication import configuration


class ReplicationTest(unittest.TestCase):
    def test_reference_schedule(self):
        config = configuration(False)
        self.assertEqual(config["growth_ms"], 500_000)
        self.assertEqual(config["training_ms"], 150_000)
        self.assertEqual(config["rest_ms"], 150_000)
        self.assertEqual(config["delay_ms"], 1.0)
        self.assertEqual(config["readout_cycles"], [0, 8, 10])

    def test_thread_choice_preserves_native_matching(self):
        default = configuration(False)
        threaded = configuration(False, threads=8)
        self.assertEqual(default["local_num_threads"], 1)
        self.assertEqual(threaded, {**default, "local_num_threads": 8})
        self.assertFalse(threaded["use_gaussian_kernel"])
        with self.assertRaises(ValueError):
            configuration(False, threads=0)

    def test_within_seed_contrast_subtracts_blank_and_baseline(self):
        def arm(growth, blank_after, cue_after):
            def rates(value):
                return {"mean_rate_hz": {"excitatory": value, "assembly": value}}

            connectivity = {
                0: {"within_contacts_per_pair": {"assembly": 0.125}},
                8: {"within_contacts_per_pair": {"assembly": 0.125 + growth}},
            }
            recall = {
                "0": {"blank": rates(1), "assembly_cue": rates(4)},
                "8": {"blank": rates(blank_after), "assembly_cue": rates(cue_after)},
            }
            return connectivity, recall

        self.assertEqual(differences(arm(0.25, 2, 8), arm(0.125, 3, 7), 8), {
            "within_assembly_contacts_per_pair": 0.125,
            "cue_evoked_exc_rate_hz": 2,
            "cue_evoked_assembly_rate_hz": 2,
        })

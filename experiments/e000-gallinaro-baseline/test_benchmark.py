import unittest
from unittest.mock import Mock, patch

from run_benchmark import benchmark_config, measure


class BenchmarkTest(unittest.TestCase):
    def test_reference_scale_and_indegrees(self):
        config = benchmark_config(False, 1000)
        self.assertEqual((config["n_excitatory"], config["n_inhibitory"]), (10000, 2500))
        self.assertEqual(config["static_indegrees"], {"EI": 1000, "IX": 250})
        self.assertNotIn("training_ms", config)

    def test_duration_must_cover_whole_updates(self):
        for duration in (0, 100.1, float("inf"), float("nan")):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                benchmark_config(True, duration)

    @patch("run_benchmark.build_network")
    def test_diagnostics_use_observed_counts(self, build_network):
        config = benchmark_config(True, 500)
        nest = Mock()
        nest.GetConnections.side_effect = [[], [None] * 120, [None] * 160, [None] * 200]
        build_network.return_value = (
            range(80), range(20), None, None, (Mock(n_events=320), Mock(n_events=40)),
        )
        result = measure(nest, config, seed=13)
        nest.Simulate.assert_called_once_with(500)
        self.assertEqual(result["mean_ee_indegree"], 1.5)
        self.assertEqual(result["mean_rate_hz"], {"excitatory": 8, "inhibitory": 4})

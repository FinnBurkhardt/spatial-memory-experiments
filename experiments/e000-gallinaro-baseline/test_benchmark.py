import unittest
from unittest.mock import Mock, call, patch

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

    @patch("run_benchmark.build_network")
    def test_warmup_and_windows_have_separate_counts(self, build_network):
        config = benchmark_config(True, 500, warmup_ms=1000, windows=2)
        config["progress_ms"] = 600
        nest = Mock()
        nest.GetConnections.side_effect = [
            [], [None] * 80, [None] * 120, [None] * 160,
            [None] * 160, [None] * 200,
        ]
        record_e, record_i = Mock(n_events=0), Mock(n_events=0)

        def simulate(duration_ms):
            if duration_ms == 500:
                record_e.n_events += 320
                record_i.n_events += 40

        nest.Simulate.side_effect = simulate
        build_network.return_value = (range(80), range(20), None, None, (record_e, record_i))
        result = measure(nest, config, seed=13)
        self.assertEqual(nest.Simulate.call_args_list, [call(600), call(400), call(500), call(500)])
        self.assertEqual(result["warmup_simulated_seconds"], 1)
        self.assertEqual(result["simulated_seconds"], 1)
        first, second = result["measurement_windows"]
        self.assertEqual(first["start_mean_ee_indegree"], 1)
        self.assertEqual(second["start_mean_ee_indegree"], 1.5)
        self.assertEqual(second["end_mean_ee_indegree"], 2)
        self.assertEqual(second["mean_rate_hz"], {"excitatory": 8, "inhibitory": 4})
        self.assertEqual(result["spike_counts"], {"excitatory": 640, "inhibitory": 80})

    def test_invalid_warmup_or_window_count_is_rejected(self):
        for warmup, windows in ((-100, 1), (250, 1), (float("nan"), 1), (0, 0)):
            with self.subTest(warmup=warmup, windows=windows), self.assertRaises(ValueError):
                benchmark_config(True, 500, warmup_ms=warmup, windows=windows)

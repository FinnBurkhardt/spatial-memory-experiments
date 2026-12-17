import unittest

import numpy as np

from generate_layouts import BINS, generate, geometry_statistics, label_width, minimum_image_squared


class LayoutTest(unittest.TestCase):
    def test_positions_and_exact_quotas_are_reproducible(self):
        exc, inh, layouts = generate(13, 80, 20, 2, 12)
        repeat = generate(13, 80, 20, 2, 12)
        for actual, expected in zip((exc, inh, layouts), repeat, strict=True):
            np.testing.assert_array_equal(actual, expected)
        self.assertTrue(((exc >= 0) & (exc < 1)).all())
        for labels in layouts:
            self.assertEqual(np.bincount(labels + 1).tolist(), [56, 12, 12])

    def test_periodic_pair_distances_and_kernel_affinity(self):
        positions = np.array([[0.99, 0.1], [0.01, 0.1], [0.5, 0.1]])
        labels = np.array([0, 0, -1])
        np.testing.assert_allclose(minimum_image_squared(positions[:1], positions)[0, 1], 0.02**2)
        stats = geometry_statistics(positions, labels, 1, 2)
        for arm in stats["kernel_widths"]:
            sigma = arm["sigma_over_L"]
            weight = np.exp(-(0.02**2) / (2 * sigma**2))
            background = np.exp(-(0.49**2) / (2 * sigma**2))
            self.assertAlmostEqual(arm["G_source_to_target_label"][0][0], weight)
            self.assertAlmostEqual(arm["H_source_to_target_label"][0][0], weight / (weight + background))

    def test_gaussian_width_and_unresolved_curve(self):
        centers = (BINS[:-1] + BINS[1:]) / 2
        width = 0.08
        self.assertAlmostEqual(label_width(np.exp(-centers**2 / (2 * width**2))), width, places=4)
        self.assertIsNone(label_width(np.zeros_like(centers)))
        self.assertIsNone(label_width(np.ones_like(centers)))

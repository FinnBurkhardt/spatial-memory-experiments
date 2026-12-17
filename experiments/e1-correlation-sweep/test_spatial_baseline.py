import tempfile
import unittest
from pathlib import Path

import numpy as np

from run_spatial_baseline import read_layouts, recall_summary


class SpatialBaselineTest(unittest.TestCase):
    def test_selects_label_zero_and_keeps_shared_positions(self):
        exc = np.array([[0.90, 0.55], [0.1, 0.34], [0.4, 0.05]])
        inh = np.array([[0.3, 0.52]])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "layouts.npz"
            np.savez(path, excitatory=exc, inhibitory=inh,
                     labels=[[0, -1, 0], [-1, 0, 0]], ell_field_over_L=[0, 0.125])
            positions, layout = read_layouts(path, [1, 0])
            np.testing.assert_array_equal(positions[0], exc)
            np.testing.assert_array_equal(layout[0][2], [1, 2])
            np.testing.assert_array_equal(layout[1][2], [0, 2])
            with self.assertRaises(ValueError):
                read_layouts(path, [0, 0])

    def test_blank_subtraction_keeps_the_three_populations_separate(self):
        summary = recall_summary(np.array([1, 2, 0, 1]), np.array([3, 1, 4, 2]),
                                 np.array([0, 2]), ne=3, seconds=0.5)
        self.assertEqual(summary, {"assembly_rate_gain_hz": 6, "outside_exc_rate_gain_hz": -2,
                                   "inhibitory_rate_gain_hz": 2})

import unittest

from partial_cue import member_response


class PartialCueTest(unittest.TestCase):
    def test_scoring_excludes_directly_stimulated_cells_and_subtracts_blank(self):
        actual = member_response([1, 2, 1, 3], [100, 4, 1, 2], [0], 0.5)
        self.assertEqual(actual["uncued_count"], 3)
        self.assertAlmostEqual(actual["uncued_mean_rate_gain_hz"], 2 / 3)
        self.assertAlmostEqual(actual["uncued_fraction_with_spike_gain"], 1 / 3)

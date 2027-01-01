import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from phyllotaxis_engine import GOLDEN_ANGLE_DEG, vogel_points, min_nearest_neighbor_dist


class TestPhyllotaxis(unittest.TestCase):
    def test_golden_angle_beats_rational_spokes(self):
        pts_gold = vogel_points(120, GOLDEN_ANGLE_DEG, 1.0)
        pts_rat = vogel_points(120, 135.0, 1.0)
        self.assertGreater(min_nearest_neighbor_dist(pts_gold[1:]), min_nearest_neighbor_dist(pts_rat[1:]))

    def test_invalid_inputs_raise(self):
        for bad in (0, -5, True):
            with self.assertRaises(ValueError):
                vogel_points(bad)
        with self.assertRaises(ValueError):
            vogel_points(10, float("nan"))


if __name__ == "__main__":
    unittest.main()

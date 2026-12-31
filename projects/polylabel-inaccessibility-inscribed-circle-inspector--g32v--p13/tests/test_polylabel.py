import unittest
from src.polylabel_engine import polylabel


class TestPolylabel(unittest.TestCase):
    def test_unit_square(self):
        sq = [[(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]]
        res = polylabel(sq, precision=1e-3)
        self.assertAlmostEqual(res.x, 5.0, places=2)
        self.assertAlmostEqual(res.y, 5.0, places=2)
        self.assertAlmostEqual(res.radius, 5.0, places=2)

    def test_concave_c_shape_beats_outside_centroid(self):
        c_poly = [[(0, 0), (10, 0), (10, 2), (2, 2), (2, 8), (10, 8), (10, 10), (0, 10)]]
        res = polylabel(c_poly, precision=1e-3)
        self.assertGreater(res.radius, 0.99)
        self.assertLess(res.centroid_radius, 0.0)


if __name__ == "__main__":
    unittest.main()

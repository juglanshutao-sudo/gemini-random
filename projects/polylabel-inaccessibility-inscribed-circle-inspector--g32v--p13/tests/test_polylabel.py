import math
import unittest
from src.polylabel_engine import polylabel


class TestPolylabel(unittest.TestCase):
    def test_unit_square_and_c_shape_and_hole(self):
        sq = [[(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]]
        res = polylabel(sq, precision=1e-3)
        self.assertAlmostEqual(res.radius, 5.0, places=2)

        c_poly = [[(0, 0), (10, 0), (10, 2), (2, 2), (2, 8), (10, 8), (10, 10), (0, 10)]]
        res_c = polylabel(c_poly, precision=1e-3)
        self.assertGreater(res_c.radius, 0.99)
        self.assertLess(res_c.centroid_radius, 0.0)

        # 10x10 square with 4x4 centered hole: exact corner inscribed radius = 3 * (2 - sqrt(2)) ~= 1.7574
        ring = [[(0, 0), (10, 0), (10, 10), (0, 10)], [(3, 3), (7, 3), (7, 7), (3, 7)]]
        res_r = polylabel(ring, precision=1e-2)
        self.assertAlmostEqual(res_r.radius, 3.0 * (2.0 - math.sqrt(2.0)), places=1)

    def test_narrow_rect_early_break_and_validation(self):
        narrow = [[(0.0, 0.0), (10.0, 0.0), (10.0, 1.0), (0.0, 1.0)]]
        res = polylabel(narrow, precision=1e-2)
        self.assertAlmostEqual(res.radius, 0.5, places=2)
        self.assertLess(res.probes, 2500)
        with self.assertRaises(ValueError):
            polylabel(narrow, precision=0.0)


if __name__ == "__main__":
    unittest.main()

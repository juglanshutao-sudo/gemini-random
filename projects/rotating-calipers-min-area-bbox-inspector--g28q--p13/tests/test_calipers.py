import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from calipers import convex_hull, min_area_bounding_box

class TestCalipers(unittest.TestCase):
    def test_rotated_rectangle_exact_area(self):
        ang = math.radians(37.0)
        c, s = math.cos(ang), math.sin(ang)
        rect = [(0, 0), (4, 0), (4, 2), (0, 2), (2, 1)]
        rot = [(x * c - y * s, x * s + y * c) for x, y in rect]
        box = min_area_bounding_box(rot)
        self.assertAlmostEqual(box["area"], 8.0, places=5)

    def test_nan_and_collinear_and_degenerate(self):
        with self.assertRaises(ValueError):
            convex_hull([(0, 0), (float("nan"), 1), (1, 1)])
        box_col = min_area_bounding_box([(0, 0), (1, 1), (2, 2)])
        self.assertAlmostEqual(box_col["area"], 0.0, places=9)
        box_tiny = min_area_bounding_box([(0, 0), (1e-14, 0), (0, 1e-14)])
        self.assertIsNotNone(box_tiny)

if __name__ == "__main__":
    unittest.main()

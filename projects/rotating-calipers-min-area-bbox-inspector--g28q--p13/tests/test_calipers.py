import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from calipers import min_area_bounding_box

class TestCalipers(unittest.TestCase):
    def test_rotated_rectangle_exact_area(self):
        ang = math.radians(37.0)
        c, s = math.cos(ang), math.sin(ang)
        pts = [(x * c - y * s, x * s + y * c) for x, y in [(0, 0), (4, 0), (4, 2), (0, 2), (2, 1)]]
        res = min_area_bounding_box(pts)
        self.assertAlmostEqual(res["area"], 8.0, places=6)

if __name__ == "__main__":
    unittest.main()

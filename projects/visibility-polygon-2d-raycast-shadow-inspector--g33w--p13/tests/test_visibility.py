import unittest
from src.visibility import compute_visibility_polygon, polygon_area


class TestVisibilityV2(unittest.TestCase):
    def test_interior_and_corner_origin(self):
        room = [((0, 0), (10, 0)), ((10, 0), (10, 10)), ((10, 10), (0, 10)), ((0, 10), (0, 0))]
        poly = compute_visibility_polygon((5.0, 5.0), room)
        self.assertAlmostEqual(polygon_area(poly), 100.0, places=2)
        # R5 regression: origin on room corner (0, 0) must not collapse visibility area to 0
        poly_corner = compute_visibility_polygon((0.0, 0.0), room)
        self.assertGreater(polygon_area(poly_corner), 90.0)


if __name__ == "__main__":
    unittest.main()

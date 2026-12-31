import unittest
from src.visibility import compute_visibility_polygon, polygon_area


class TestVisibilityPolygon(unittest.TestCase):
    def test_empty_room_full_area_and_obstacle_shadow(self):
        room = [((0, 0), (10, 0)), ((10, 0), (10, 10)), ((10, 10), (0, 10)), ((0, 10), (0, 0))]
        poly_open = compute_visibility_polygon((5.0, 5.0), room)
        self.assertAlmostEqual(polygon_area(poly_open), 100.0, places=2)
        pillar = [((2, 2), (4, 2)), ((4, 2), (4, 4)), ((4, 4), (2, 4)), ((2, 4), (2, 2))]
        poly_occ = compute_visibility_polygon((5.0, 5.0), room + pillar)
        self.assertLess(polygon_area(poly_occ), 92.0)


if __name__ == "__main__":
    unittest.main()

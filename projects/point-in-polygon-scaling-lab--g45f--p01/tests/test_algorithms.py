import random
import unittest
from src.algorithms import (
    make_regular_convex,
    make_star_concave,
    pip_bbox_ray,
    pip_convex_binary,
    pip_ray_casting,
    pip_winding_number,
    polygon_bbox,
)


class TestPointInPolygon(unittest.TestCase):
    def test_convex_agreement_and_boundary(self):
        poly = make_regular_convex(64, 50.0)
        bbox = polygon_bbox(poly)
        rng = random.Random(42)
        for _ in range(200):
            pt = (rng.uniform(-70, 70), rng.uniform(-70, 70))
            r1 = pip_ray_casting(pt, poly)
            r2 = pip_winding_number(pt, poly)
            r3 = pip_bbox_ray(pt, poly, bbox)
            r4 = pip_convex_binary(pt, poly)
            self.assertEqual(r1, r2)
            self.assertEqual(r1, r3)
            self.assertEqual(r1, r4)
        # Vertex & midpoint boundary checks
        self.assertTrue(pip_ray_casting(poly[0], poly))
        self.assertTrue(pip_winding_number(poly[0], poly))
        self.assertTrue(pip_convex_binary(poly[0], poly))

    def test_star_concave_agreement(self):
        poly = make_star_concave(32, 100.0, 40.0)
        bbox = polygon_bbox(poly)
        self.assertTrue(pip_ray_casting((0.0, 0.0), poly))
        self.assertTrue(pip_winding_number((0.0, 0.0), poly))
        self.assertFalse(pip_bbox_ray((120.0, 0.0), poly, bbox))
        rng = random.Random(99)
        for _ in range(200):
            pt = (rng.uniform(-110, 110), rng.uniform(-110, 110))
            self.assertEqual(pip_ray_casting(pt, poly), pip_winding_number(pt, poly))
            self.assertEqual(pip_ray_casting(pt, poly), pip_bbox_ray(pt, poly, bbox))

    def test_invalid_polygon(self):
        with self.assertRaises(ValueError):
            pip_ray_casting((0, 0), [(0, 0), (1, 1)])
        with self.assertRaises(ValueError):
            pip_convex_binary((0, 0), [(0, 0), (1, 1)])


if __name__ == "__main__":
    unittest.main()

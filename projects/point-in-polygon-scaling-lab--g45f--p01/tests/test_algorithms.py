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
    def test_convex_agreement(self) -> None:
        poly = make_regular_convex(64, 50.0)
        bbox = polygon_bbox(poly)
        rng = random.Random(101)
        for _ in range(200):
            pt = (rng.uniform(-70, 70), rng.uniform(-70, 70))
            r1 = pip_ray_casting(pt, poly)
            r2 = pip_winding_number(pt, poly)
            r3 = pip_bbox_ray(pt, poly, bbox)
            r4 = pip_convex_binary(pt, poly)
            self.assertEqual(r1, r2)
            self.assertEqual(r1, r3)
            self.assertEqual(r1, r4)

    def test_concave_star_agreement(self) -> None:
        poly = make_star_concave(32, 100.0, 40.0)
        bbox = polygon_bbox(poly)
        rng = random.Random(202)
        for _ in range(200):
            pt = (rng.uniform(-120, 120), rng.uniform(-120, 120))
            self.assertEqual(pip_ray_casting(pt, poly), pip_winding_number(pt, poly))
            self.assertEqual(pip_ray_casting(pt, poly), pip_bbox_ray(pt, poly, bbox))

    def test_boundary_and_scale_invariance(self) -> None:
        for scale in (1e-8, 1.0, 1e9):
            sq = [(0.0, 0.0), (scale, 0.0), (scale, scale), (0.0, scale)]
            self.assertTrue(pip_convex_binary((0.5 * scale, 0.5 * scale), sq))
            self.assertFalse(pip_convex_binary((1.5 * scale, 0.5 * scale), sq))
            self.assertTrue(pip_ray_casting((0.5 * scale, 0.0), sq))
            self.assertTrue(pip_winding_number((0.0, 0.5 * scale), sq))
            self.assertTrue(pip_convex_binary((0.5 * scale, 0.0), sq))
            self.assertFalse(pip_ray_casting((0.5 * scale, -1e-3 * scale), sq))

    def test_convex_rejects_cw_and_degenerate(self) -> None:
        cw_sq = [(0.0, 0.0), (0.0, 10.0), (10.0, 10.0), (10.0, 0.0)]
        with self.assertRaises(ValueError):
            pip_convex_binary((5.0, 5.0), cw_sq)
        collinear = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
        with self.assertRaises(ValueError):
            pip_convex_binary((1.0, 0.0), collinear)


if __name__ == "__main__":
    unittest.main()

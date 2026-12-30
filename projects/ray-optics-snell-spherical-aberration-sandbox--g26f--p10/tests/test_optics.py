import math
import unittest
from src.optics import (
    BiconvexLens,
    Vec2,
    compute_longitudinal_spherical_aberration,
    refract_or_reflect,
    trace_ray_through_lens,
)


class TestRayOptics(unittest.TestCase):
    def test_snell_and_total_internal_reflection(self):
        # Glass (n=1.5) to Air (n=1.0), critical angle = arcsin(1/1.5) = 41.81 deg
        ang = math.radians(50.0)
        d = Vec2(math.cos(ang), math.sin(ang))
        n = Vec2(-1.0, 0.0)
        out, tir = refract_or_reflect(d, n, 1.5, 1.0)
        self.assertTrue(tir)
        self.assertAlmostEqual(out.x, -d.x, places=6)

        ang2 = math.radians(20.0)
        d2 = Vec2(math.cos(ang2), math.sin(ang2))
        out2, tir2 = refract_or_reflect(d2, n, 1.5, 1.0)
        self.assertFalse(tir2)
        self.assertAlmostEqual(1.5 * math.sin(ang2), 1.0 * abs(out2.y), places=6)

    def test_spherical_aberration_positive_for_biconvex_lens(self):
        lens = BiconvexLens(center_x=0.0, radius=180.0, thickness=34.0, aperture=85.0, n_glass=1.52)
        x_par, x_mar, lsa = compute_longitudinal_spherical_aberration(lens)
        # Marginal rays bend more strongly and cross closer to the lens than paraxial rays
        self.assertGreater(x_par, x_mar)
        self.assertGreater(lsa, 5.0)
        pts, xf, tir = trace_ray_through_lens(0.0, lens)
        self.assertFalse(tir)
        self.assertEqual(len(pts), 4)


if __name__ == "__main__":
    unittest.main()

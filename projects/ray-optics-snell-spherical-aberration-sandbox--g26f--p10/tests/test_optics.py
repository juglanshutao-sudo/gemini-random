import math
import unittest
from src.optics import (
    BiconvexLens,
    Vec2,
    compute_longitudinal_spherical_aberration,
    refract_or_reflect,
    trace_ray_through_lens,
)


class TestRayOpticsV2(unittest.TestCase):
    def test_snell_and_total_internal_reflection(self):
        ang = math.radians(50.0)
        d = Vec2(math.cos(ang), math.sin(ang))
        out, tir = refract_or_reflect(d, Vec2(-1.0, 0.0), 1.5, 1.0)
        self.assertTrue(tir)
        self.assertAlmostEqual(out.x, -d.x, places=6)

        ang2 = math.radians(20.0)
        d2 = Vec2(math.cos(ang2), math.sin(ang2))
        out2, tir2 = refract_or_reflect(d2, Vec2(-1.0, 0.0), 1.5, 1.0)
        self.assertFalse(tir2)
        self.assertAlmostEqual(1.5 * math.sin(ang2), 1.0 * abs(out2.y), places=6)

    def test_spherical_aberration_and_geometry_guards(self):
        with self.assertRaises(ValueError):
            BiconvexLens(center_x=0.0, radius=100.0, thickness=10.0, aperture=90.0, n_glass=1.52)
        lens = BiconvexLens(center_x=0.0, radius=180.0, thickness=58.0, aperture=85.0, n_glass=1.52)
        x_par, x_mar, lsa = compute_longitudinal_spherical_aberration(lens)
        self.assertGreater(x_par, x_mar)
        self.assertGreater(lsa, 5.0)
        # Ray outside aperture passes straight through
        pts_miss, xf_miss, tir_miss = trace_ray_through_lens(120.0, lens)
        self.assertFalse(tir_miss)
        self.assertIsNone(xf_miss)
        self.assertEqual(len(pts_miss), 2)


if __name__ == "__main__":
    unittest.main()

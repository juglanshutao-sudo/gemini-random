import unittest
import math
from src.solvers import brute_force_cp, shamos_hoey_dc, sweep_line_x, rabin_grid_cp, generate_points


class TestClosestPairV2(unittest.TestCase):
    def test_exact_agreement_all_regimes(self):
        for reg in ("Uniform_Square", "Gaussian_Clusters", "Same_X_Degenerate", "Lattice_Jitter"):
            pts = generate_points(reg, n=120, seed=11)
            ref = brute_force_cp(pts).dist
            for fn in (shamos_hoey_dc, sweep_line_x, lambda p: rabin_grid_cp(p, seed=11)):
                r = fn(pts)
                self.assertAlmostEqual(r.dist, ref, places=9, msg=f"{r.method} on {reg}")

    def test_edge_cases_and_extreme_scales(self):
        for fn in (brute_force_cp, shamos_hoey_dc, sweep_line_x, rabin_grid_cp):
            with self.assertRaises(ValueError):
                fn([])
            with self.assertRaises(ValueError):
                fn([(0.0, 0.0)])
            with self.assertRaises(ValueError):
                fn([(0.0, 0.0), (float("nan"), 1.0)])

            # Subnormal/tiny scale must not underflow to 0
            r_tiny = fn([(0.0, 0.0), (1e-200, 0.0), (1.0, 0.0)])
            self.assertAlmostEqual(r_tiny.dist, 1e-200, delta=1e-210)

            # Huge scale must not overflow to inf
            r_big = fn([(0.0, 0.0), (1e200, 0.0)])
            self.assertTrue(math.isfinite(r_big.dist))
            self.assertAlmostEqual(r_big.dist / 1e200, 1.0, places=9)


if __name__ == "__main__":
    unittest.main()

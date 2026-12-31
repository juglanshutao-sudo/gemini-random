import unittest
from src.solvers import brute_force_cp, shamos_hoey_dc, sweep_line_x, rabin_grid_cp, make_points


class TestClosestPair(unittest.TestCase):
    def test_exact_agreement_across_regimes(self):
        for reg in ("Uniform_Square", "Thin_Vertical_Strip", "Clustered_Gaussian", "Lattice_Jitter"):
            pts = make_points(reg, n=80, seed=7)
            ref = brute_force_cp(pts).dist
            for fn in (shamos_hoey_dc, sweep_line_x, lambda p: rabin_grid_cp(p, seed=3)):
                self.assertAlmostEqual(fn(pts).dist, ref, places=9)

    def test_duplicate_zero_distance(self):
        pts = [(0.0, 0.0), (1.0, 1.0), (0.0, 0.0), (2.0, 3.0)]
        for fn in (brute_force_cp, shamos_hoey_dc, sweep_line_x, rabin_grid_cp):
            self.assertAlmostEqual(fn(pts).dist, 0.0, places=12)


if __name__ == "__main__":
    unittest.main()

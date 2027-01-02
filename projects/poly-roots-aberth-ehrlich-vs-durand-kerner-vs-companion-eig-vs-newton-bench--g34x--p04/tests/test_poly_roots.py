import unittest
import numpy as np
from src.poly_solvers import SOLVERS, generate_polynomial, hausdorff_root_error, poly_from_roots


class TestPolyRootSolvers(unittest.TestCase):
    def test_all_families_degree_16(self):
        for fam in ("unit_circle", "chebyshev_like", "clustered"):
            coeffs, exact = generate_polynomial(16, fam, seed=5)
            for name, fn in SOLVERS:
                roots = fn(coeffs)
                self.assertEqual(len(roots), 16)
                err = hausdorff_root_error(roots, exact)
                self.assertLess(err, 1e-4, f"{name} ({fam}) error too high: {err}")

    def test_clustered_degree_28_no_blowup(self):
        coeffs, exact = generate_polynomial(28, "clustered", seed=3)
        for name, fn in SOLVERS:
            roots = fn(coeffs)
            err = hausdorff_root_error(roots, exact)
            self.assertLess(err, 1e-2, f"{name} blew up on clustered d=28: {err}")

    def test_large_radius_roots(self):
        exact = np.array([10.0 + 2.0j, -12.0, 5.0 - 8.0j, -3.0 + 9.0j])
        coeffs = poly_from_roots(exact)
        for name, fn in SOLVERS:
            roots = fn(coeffs)
            self.assertLess(hausdorff_root_error(roots, exact), 1e-8, f"{name} failed large radius")


if __name__ == "__main__":
    unittest.main()

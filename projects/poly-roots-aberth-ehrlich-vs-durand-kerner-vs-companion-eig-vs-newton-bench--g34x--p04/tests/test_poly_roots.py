import unittest
from src.poly_solvers import SOLVERS, generate_polynomial, hausdorff_root_error


class TestPolyRootSolvers(unittest.TestCase):
    def test_unit_circle_roots(self):
        coeffs, exact = generate_polynomial(12, "unit_circle", seed=5)
        for name, fn in SOLVERS:
            roots = fn(coeffs)
            self.assertEqual(len(roots), 12)
            err = hausdorff_root_error(roots, exact)
            self.assertLess(err, 1e-6, f"{name} error too high: {err}")


if __name__ == "__main__":
    unittest.main()

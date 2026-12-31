import math, unittest
import numpy as np
from src.quadrature import composite_simpson, romberg_quad, gauss_legendre_quad, clenshaw_curtis_quad


class TestQuadrature(unittest.TestCase):
    def test_exact_on_polynomial_and_runge(self):
        f = lambda x: 1.0 / (1.0 + 25.0 * x * x)
        exact = 2.0 * math.atan(5.0) / 5.0
        for fn, tol in (
            (composite_simpson, 1e-3),
            (romberg_quad, 5e-4),
            (gauss_legendre_quad, 5e-6),
            (clenshaw_curtis_quad, 5e-5),
        ):
            self.assertAlmostEqual(fn(f, -1.0, 1.0, 33), exact, delta=tol)


if __name__ == "__main__":
    unittest.main()

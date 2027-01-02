import math
import unittest
from src.quadrature import composite_simpson, romberg_quad, gauss_legendre_quad, clenshaw_curtis_quad


class TestQuadrature(unittest.TestCase):
    def test_runge_accuracy(self):
        f = lambda x: 1.0 / (1.0 + 25.0 * x * x)
        exact = 2.0 * math.atan(5.0) / 5.0
        self.assertLess(abs(composite_simpson(f, -1.0, 1.0, 33) - exact), 5e-3)
        self.assertLess(abs(romberg_quad(f, -1.0, 1.0, 33) - exact), 5e-4)
        self.assertLess(abs(gauss_legendre_quad(f, -1.0, 1.0, 33) - exact), 5e-6)
        self.assertLess(abs(clenshaw_curtis_quad(f, -1.0, 1.0, 33) - exact), 5e-5)

    def test_scalar_returning_callable(self):
        f = lambda x: 1.0
        for fn in (composite_simpson, romberg_quad, gauss_legendre_quad, clenshaw_curtis_quad):
            self.assertAlmostEqual(fn(f, -1.0, 1.0, 9), 2.0, places=12)

    def test_invalid_n_pts(self):
        f = lambda x: x * x
        for fn in (composite_simpson, romberg_quad, gauss_legendre_quad, clenshaw_curtis_quad):
            with self.assertRaises(ValueError):
                fn(f, -1.0, 1.0, 0)
            with self.assertRaises(ValueError):
                fn(f, -1.0, 1.0, True)


if __name__ == "__main__":
    unittest.main()

import math
import unittest

from src.algorithms import root_bisection, root_brent, root_newton, root_secant


class TestRootFinding(unittest.TestCase):
    def test_cubic_root_agreement(self) -> None:
        f = lambda x: x**3 - 2 * x - 5
        df = lambda x: 3 * x**2 - 2
        r1, _ = root_bisection(f, 1.0, 3.0, 1e-12)
        r2, _ = root_secant(f, 2.8, 2.6, 1e-12)
        r3, _ = root_newton(f, df, 2.8, 1e-12)
        r4, _ = root_brent(f, 1.0, 3.0, 1e-12)
        for r in (r1, r2, r3, r4):
            self.assertAlmostEqual(r, 2.0945514815423265, places=10)

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            root_bisection(lambda x: x * x + 1.0, -1.0, 1.0)
        with self.assertRaises(ValueError):
            root_brent(lambda x: x * x + 1.0, -1.0, 1.0)


if __name__ == "__main__":
    unittest.main()

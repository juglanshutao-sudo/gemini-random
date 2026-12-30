import cmath, math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from stencils import forward_diff, central_diff_2, central_diff_4, complex_step_diff


class TestStencils(unittest.TestCase):
    def test_complex_step_and_polynomial_exactness(self):
        f = lambda x: (cmath.exp(x) * cmath.sin(x)) if isinstance(x, complex) else (math.exp(x) * math.sin(x))
        x = 1.2
        exact = math.exp(x) * (math.sin(x) + math.cos(x))
        self.assertLess(abs(forward_diff(f, x, 1e-7) - exact), 1e-6)
        self.assertLess(abs(central_diff_2(f, x, 1e-5) - exact), 1e-9)
        self.assertLess(abs(central_diff_4(f, x, 1e-3) - exact), 1e-11)
        self.assertLess(abs(complex_step_diff(f, x, 1e-12) - exact), 1e-14)
        # Degree-4 polynomial exact for central_diff_4
        poly = lambda t: 3.0 * t ** 4 - 2.0 * t ** 3 + 5.0 * t - 7.0
        dpoly = lambda t: 12.0 * t ** 3 - 6.0 * t ** 2 + 5.0
        self.assertAlmostEqual(central_diff_4(poly, 1.3, 0.1), dpoly(1.3), places=10)

    def test_non_holomorphic_and_invalid_inputs(self):
        with self.assertRaises(TypeError):
            complex_step_diff(abs, 1.0, 1e-8)
        with self.assertRaises(ValueError):
            forward_diff(math.sin, 1.0, 0.0)
        with self.assertRaises(ValueError):
            central_diff_2(math.sin, float("nan"), 1e-4)
        with self.assertRaises(ValueError):
            central_diff_4(math.sin, True, 1e-4)


if __name__ == "__main__":
    unittest.main()

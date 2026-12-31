"""Unit tests for P12 Cycloid Brachistochrone Studio."""
import math
import unittest

from src.core import brachistochrone_time, compare_curves, solve_cycloid_params, straight_line_time


class TestBrachistochrone(unittest.TestCase):
    def test_cycloid_endpoints_and_optimality(self):
        for dx, dy in [(2.0, 2.0), (6.0, 3.0), (10.0, 1.5), (1.0, 4.0)]:
            r, th = solve_cycloid_params(dx, dy)
            self.assertAlmostEqual(r * (th - math.sin(th)), dx, places=7)
            self.assertAlmostEqual(r * (1.0 - math.cos(th)), dy, places=7)
            cmp = compare_curves(dx, dy)
            self.assertLess(cmp["cycloid_s"], cmp["parabola_s"])
            self.assertLess(cmp["cycloid_s"], cmp["straight_line_s"])

    def test_special_pi_half_cycloid(self):
        # At theta = pi, dx = pi*R, dy = 2*R => T = pi*sqrt(R/g)
        r = 2.0
        t = brachistochrone_time(math.pi * r, 2.0 * r, g=9.80665)
        self.assertAlmostEqual(t, math.pi * math.sqrt(r / 9.80665), places=8)
        self.assertGreater(straight_line_time(math.pi * r, 2.0 * r), t)

    def test_validation(self):
        with self.assertRaises(TypeError):
            solve_cycloid_params(True, 2.0)
        with self.assertRaises(ValueError):
            solve_cycloid_params(-1.0, 2.0)
        with self.assertRaises(ValueError):
            solve_cycloid_params(float("inf"), 2.0)


if __name__ == "__main__":
    unittest.main()

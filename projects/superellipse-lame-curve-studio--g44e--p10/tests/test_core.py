"""Unit tests for P10 Superellipse & Lame Curve Studio."""
import math
import unittest

from src.core import curvature_at_diagonal, exact_area, perimeter_approx, sample_curve, shoelace_area


class TestSuperellipse(unittest.TestCase):
    def test_exact_area_identities(self):
        # n=2 -> ellipse pi*a*b
        self.assertAlmostEqual(exact_area(3.0, 5.0, 2.0), math.pi * 15.0, places=9)
        # n=1 -> rhombus 2*a*b
        self.assertAlmostEqual(exact_area(4.0, 6.0, 1.0), 48.0, places=9)
        # n=2/3 -> astroid (3/8)*pi*a*b
        self.assertAlmostEqual(exact_area(2.0, 2.0, 2.0 / 3.0), 1.5 * math.pi, places=6)

    def test_numerical_agreement_and_curvature(self):
        for n in (1.0, 2.0, 2.5, 4.0):
            pts = sample_curve(10.0, 6.0, n, num_points=1024)
            self.assertAlmostEqual(shoelace_area(pts), exact_area(10.0, 6.0, n), delta=0.15)
        # Circle of radius 5 has curvature 1/5 everywhere
        self.assertAlmostEqual(curvature_at_diagonal(5.0, 5.0, 2.0), 0.2, places=9)
        self.assertAlmostEqual(perimeter_approx(5.0, 5.0, 2.0, 1024), 10.0 * math.pi, delta=0.01)

    def test_validation(self):
        with self.assertRaises(TypeError):
            exact_area(True, 2.0, 2.0)
        with self.assertRaises(ValueError):
            exact_area(1.0, float("nan"), 2.0)
        with self.assertRaises(ValueError):
            exact_area(1.0, 2.0, -1.0)


if __name__ == "__main__":
    unittest.main()

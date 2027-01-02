import unittest
import math
from src.core import EpitrochoidSpec, closure_revolutions, sample_curve, arc_length, max_radius


class TestEpitrochoid(unittest.TestCase):
    def test_cardioid_exact_arc_length(self):
        # Cardioid: epitrochoid with R=r=d=1 has exact perimeter 16*r = 16
        spec = EpitrochoidSpec(R=1, r=1, d=1.0, mode="epitrochoid")
        pts = sample_curve(spec, samples_per_rev=1000)
        self.assertAlmostEqual(arc_length(pts), 16.0, places=2)
        self.assertAlmostEqual(pts[0][0], pts[-1][0], places=6)
        self.assertAlmostEqual(pts[0][1], pts[-1][1], places=6)

    def test_closure_and_envelope(self):
        self.assertEqual(closure_revolutions(12, 8), (2, 3))
        self.assertAlmostEqual(max_radius(EpitrochoidSpec(7, 3, 4.0, "epitrochoid")), 14.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            sample_curve(EpitrochoidSpec(0, 3, 1.0))
        with self.assertRaises(TypeError):
            closure_revolutions(True, 3)


    def test_v2_nonfinite_and_degenerate_hypo(self):
        with self.assertRaises(ValueError):
            sample_curve(EpitrochoidSpec(5, 3, float("nan")))
        pts = sample_curve(EpitrochoidSpec(5, 5, 3.0, "hypotrochoid"))
        self.assertAlmostEqual(arc_length(pts), 0.0, places=9)

if __name__ == "__main__":
    unittest.main()

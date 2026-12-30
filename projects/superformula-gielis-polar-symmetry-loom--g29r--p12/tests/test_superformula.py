import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from superformula import superformula_radius, sample_curve, export_svg


class TestSuperformula(unittest.TestCase):
    def test_unit_circle_overflow_and_guards(self):
        pts = sample_curve(m=4, n1=2, n2=2, n3=2, steps=64)
        for x, y in pts:
            self.assertAlmostEqual(math.hypot(x, y), 1.0, places=6)
        self.assertIn("<svg", export_svg(pts))
        # Tiny n1 overflow guard (R5 finding)
        self.assertEqual(superformula_radius(0.0, m=4, n1=0.01, n2=2, n3=2, a=100, b=100), 0.0)
        # Negative n2 at cos=0 guard
        self.assertEqual(superformula_radius(math.pi / 2.0, m=4, n1=1, n2=-2, n3=2), 0.0)
        with self.assertRaises(ValueError):
            superformula_radius(0.0, n1=0.0)
        with self.assertRaises(ValueError):
            export_svg(pts, scale=0.0)


if __name__ == "__main__":
    unittest.main()

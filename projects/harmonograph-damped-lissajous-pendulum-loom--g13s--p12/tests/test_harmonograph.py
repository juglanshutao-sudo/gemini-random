import math
import unittest
from src.harmonograph_math import sample_harmonograph, export_svg


class TestHarmonographV2(unittest.TestCase):
    def test_damping_rotary_analytical_and_guards(self):
        pts = sample_harmonograph(steps=500, duration=30.0, rot_amp=0.3)
        self.assertEqual(len(pts), 501)
        r_start = max(abs(x) + abs(y) for x, y in pts[:20])
        r_end = max(abs(x) + abs(y) for x, y in pts[-20:])
        self.assertLess(r_end, r_start)
        svg = export_svg(pts)
        self.assertTrue(svg.startswith("<svg") and svg.endswith("</svg>"))

        # Analytical check at t=0
        p0 = sample_harmonograph(p1=0.0, p2=math.pi/2, a1=1.0, a2=0.5, rot_amp=0.2, steps=10, duration=1.0)[0]
        self.assertAlmostEqual(p0[0], 0.7, places=6)

        with self.assertRaises(ValueError):
            sample_harmonograph(steps=0)
        with self.assertRaises(ValueError):
            export_svg([])


if __name__ == "__main__":
    unittest.main()

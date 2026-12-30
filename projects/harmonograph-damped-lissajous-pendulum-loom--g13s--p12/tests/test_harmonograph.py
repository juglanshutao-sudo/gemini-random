import unittest
from src.harmonograph_math import sample_harmonograph, export_svg


class TestHarmonograph(unittest.TestCase):
    def test_damping_and_svg(self):
        pts = sample_harmonograph(steps=500, duration=30.0)
        self.assertEqual(len(pts), 501)
        r_start = max(abs(x) + abs(y) for x, y in pts[:20])
        r_end = max(abs(x) + abs(y) for x, y in pts[-20:])
        self.assertLess(r_end, r_start)
        svg = export_svg(pts)
        self.assertTrue(svg.startswith("<svg") and svg.endswith("</svg>"))


if __name__ == "__main__":
    unittest.main()

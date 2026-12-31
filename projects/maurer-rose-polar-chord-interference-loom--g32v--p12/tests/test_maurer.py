import unittest
from src.maurer_engine import maurer_points, analyze_maurer, export_svg


class TestMaurer(unittest.TestCase):
    def test_geometry_and_svg(self):
        pts = maurer_points(6, 71)
        self.assertEqual(len(pts), 361)
        info = analyze_maurer(6, 71)
        self.assertEqual(info["petals"], 12)
        self.assertEqual(info["angular_period"], 360)
        svg = export_svg(6, 71)
        self.assertIn("<svg", svg)
        self.assertIn("<polyline", svg)


if __name__ == "__main__":
    unittest.main()

import unittest
from src.maurer_engine import maurer_points, analyze_maurer, export_svg


class TestMaurer(unittest.TestCase):
    def test_geometry_negative_n_and_degenerate(self):
        self.assertEqual(len(maurer_points(6, 71)), 361)
        info = analyze_maurer(6, 71)
        self.assertEqual(info["petals"], 12)
        self.assertFalse(info["degenerate"])
        self.assertEqual(analyze_maurer(-3, 71)["petals"], 3)
        self.assertTrue(analyze_maurer(6, 90)["degenerate"])
        self.assertIn("<polyline", export_svg(6, 71))


if __name__ == "__main__":
    unittest.main()

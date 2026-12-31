import unittest
from src.gosper_loom import estimate_box_dimension, export_svg, generate_gosper_points


class TestGosper(unittest.TestCase):
    def test_order4_and_empty_svg_guards(self):
        pts = generate_gosper_points(4)
        self.assertEqual(len(pts) - 1, 7 ** 4)
        self.assertGreater(estimate_box_dimension(pts), 1.3)
        self.assertIn("<polyline", export_svg(pts))
        self.assertTrue(export_svg([]).startswith("<svg"))
        self.assertIn("400.00", export_svg(generate_gosper_points(0)))  # vertically centered
        with self.assertRaises(ValueError):
            generate_gosper_points(6)


if __name__ == "__main__":
    unittest.main()

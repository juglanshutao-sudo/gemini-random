import unittest
from src.gosper_loom import estimate_box_dimension, export_svg, generate_gosper_points


class TestGosper(unittest.TestCase):
    def test_order4_segments_and_svg(self):
        pts = generate_gosper_points(4)
        self.assertEqual(len(pts) - 1, 7 ** 4)
        dim = estimate_box_dimension(pts)
        self.assertGreater(dim, 1.3)
        svg = export_svg(pts)
        self.assertTrue(svg.startswith("<svg") and "<polyline" in svg)

    def test_order_guard(self):
        with self.assertRaises(ValueError):
            generate_gosper_points(6)


if __name__ == "__main__":
    unittest.main()

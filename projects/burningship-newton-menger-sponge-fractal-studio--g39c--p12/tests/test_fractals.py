import unittest
from src.fractals import burning_ship_escape, newton_cubic_basin, menger_slice_svg


class TestFractals(unittest.TestCase):
    def test_fractals(self):
        self.assertGreaterEqual(burning_ship_escape(-1.75, -0.03), 0.0)
        root, iters = newton_cubic_basin(0.9, 0.1)
        self.assertEqual(root, 0)
        self.assertGreater(iters, 0)
        svg = menger_slice_svg(depth=2, size=270.0)
        self.assertIn("<svg", svg)
        with self.assertRaises(ValueError):
            menger_slice_svg(depth=2, size=-10.0)

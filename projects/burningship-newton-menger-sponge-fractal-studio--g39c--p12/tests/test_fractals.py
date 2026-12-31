import unittest
from src.fractals import burning_ship_escape, newton_cubic_basin, menger_sponge_svg


class TestFractals(unittest.TestCase):
    def test_fractals_core(self):
        self.assertEqual(burning_ship_escape(0.0, 0.0, max_iter=30), 30.0)
        root, it = newton_cubic_basin(1.05, 0.02)
        self.assertEqual(root, 0)
        self.assertLess(it, 10)
        svg = menger_sponge_svg(depth=2, size=270.0)
        self.assertIn("<svg", svg)
        self.assertEqual(svg.count("<rect"), 1 + 1 + 8)

    def test_r5_p0_regressions(self):
        with self.assertRaises(ValueError):
            menger_sponge_svg(depth=1.5)
        with self.assertRaises(ValueError):
            menger_sponge_svg(depth=True)
        with self.assertRaises(ValueError):
            menger_sponge_svg(depth=2, size=float("nan"))
        # Overflow-safe large input in Newton basin
        root, it = newton_cubic_basin(1e200, 0.0, max_iter=20)
        self.assertIsInstance(root, int)
        with self.assertRaises(ValueError):
            burning_ship_escape(float("nan"), 0.0)


if __name__ == "__main__":
    unittest.main()

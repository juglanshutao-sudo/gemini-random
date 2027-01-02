import unittest
from src.halftone_engine import ordered_bayer_dither, floyd_steinberg_dither, weighted_lloyd_stipple


class TestHalftone(unittest.TestCase):
    def test_dither_mean_preservation(self):
        img = [[0.5] * 16 for _ in range(16)]
        b = ordered_bayer_dither(img)
        fs = floyd_steinberg_dither(img)
        self.assertAlmostEqual(sum(sum(r) for r in b) / 256.0, 0.5, delta=0.05)
        self.assertAlmostEqual(sum(sum(r) for r in fs) / 256.0, 0.5, delta=0.05)

    def test_lloyd_stipple_bounds(self):
        img = [[c / 15.0 for c in range(16)] for _ in range(16)]
        pts = weighted_lloyd_stipple(img, n_points=12, iters=3, seed=1)
        self.assertEqual(len(pts), 12)
        # Darker left half should attract average x < 8.0
        self.assertLess(sum(x for x, _ in pts) / len(pts), 8.0)


if __name__ == "__main__":
    unittest.main()

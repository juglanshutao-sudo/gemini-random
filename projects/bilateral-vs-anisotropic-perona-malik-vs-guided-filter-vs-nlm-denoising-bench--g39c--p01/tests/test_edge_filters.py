import unittest
import numpy as np
from src.edge_filters import (
    make_phantom, psnr, edge_preservation_index,
    bilateral_filter, perona_malik_diffusion, guided_filter, nlm_filter,
)


class TestEdgeFilters(unittest.TestCase):
    def test_denoising_improves_psnr(self):
        clean = make_phantom(48, seed=0)
        rng = np.random.default_rng(7)
        noisy = np.clip(clean + rng.normal(0.0, 0.12, clean.shape), 0.0, 1.0)
        base = psnr(clean, noisy)
        for fn in (
            lambda x: bilateral_filter(x, 3, 2.0, 0.25),
            lambda x: perona_malik_diffusion(x, 12, 0.15, 0.2),
            lambda x: guided_filter(x, 3, 0.02),
            lambda x: nlm_filter(x, 3, 1, 0.15),
        ):
            out = fn(noisy)
            self.assertEqual(out.shape, clean.shape)
            self.assertGreater(psnr(clean, out), base + 2.0)
            self.assertGreater(edge_preservation_index(clean, out), 0.70)

    def test_make_phantom_uses_seed(self):
        p0 = make_phantom(32, seed=0)
        p1 = make_phantom(32, seed=1)
        self.assertGreater(float(np.abs(p0 - p1).max()), 0.1)

    def test_validation_guards(self):
        bad = np.array([[0.1, np.nan], [0.2, 0.3]])
        with self.assertRaises(ValueError):
            bilateral_filter(bad)
        with self.assertRaises(ValueError):
            guided_filter(np.ones((8, 8)), eps=0.0)
        with self.assertRaises(ValueError):
            perona_malik_diffusion(np.ones((8, 8)), gamma=0.5)
        with self.assertRaises(ValueError):
            psnr(np.ones((8, 8)), np.ones((8, 7)))


if __name__ == "__main__":
    unittest.main()

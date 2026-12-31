import unittest
import numpy as np
from src.edge_filters import (
    make_phantom, psnr, edge_preservation_index,
    bilateral_filter, perona_malik_diffusion, guided_filter, nlm_filter,
)


class TestEdgeFilters(unittest.TestCase):
    def test_denoising_improves_psnr(self):
        clean, mask = make_phantom(48)
        rng = np.random.default_rng(7)
        noisy = np.clip(clean + rng.normal(0.0, 0.12, size=clean.shape), 0.0, 1.0)
        base_psnr = psnr(clean, noisy)
        for out in [
            bilateral_filter(noisy, radius=2, sigma_s=2.0, sigma_r=0.22),
            perona_malik_diffusion(noisy, n_iter=10, kappa=0.16, gamma=0.18),
            guided_filter(noisy, radius=2, eps=0.018),
            nlm_filter(noisy, patch_radius=1, search_radius=3, h_param=0.14),
        ]:
            self.assertEqual(out.shape, clean.shape)
            self.assertGreater(psnr(clean, out), base_psnr + 2.0)
            self.assertGreater(edge_preservation_index(clean, out, mask), 0.5)

    def test_invalid_params(self):
        img = np.zeros((16, 16))
        with self.assertRaises(ValueError):
            bilateral_filter(img, radius=0)
        with self.assertRaises(ValueError):
            perona_malik_diffusion(img, gamma=0.5)
        with self.assertRaises(ValueError):
            guided_filter(img, eps=0.0)
        with self.assertRaises(ValueError):
            nlm_filter(img, h_param=-1.0)

import unittest
import numpy as np
from src.tomography import (
    make_shepp_phantom, radon_matrix, radon_forward_oversampled,
    fbp_reconstruct, sart_reconstruct, cgls_reconstruct, nrmse,
)


class TestTomography(unittest.TestCase):
    def test_unclipped_fbp_disk_amplitude(self):
        """R2 P0 regression: unclipped FBP on uniform unit disk must have center amplitude ~1.0 (not 2.0)."""
        n = 32
        coords = np.linspace(-1, 1, n)
        yy, xx = np.meshgrid(coords, coords, indexing="ij")
        disk = ((xx ** 2 + yy ** 2) <= 0.55 ** 2).astype(np.float64)
        A, angles = radon_matrix(n, 48)
        sino = (A @ disk.ravel()).reshape(48, n)
        rec = fbp_reconstruct(sino, angles, "ram-lak", clip=False)
        center_mean = float(rec[(xx ** 2 + yy ** 2) <= 0.30 ** 2].mean())
        self.assertGreater(center_mean, 0.85)
        self.assertLess(center_mean, 1.15)

    def test_all_reconstructors_converge(self):
        n = 24
        A, _ = radon_matrix(n, 32)
        clean, sino, angles = radon_forward_oversampled(n, 32, seed=0, oversample=2)
        for rec in (
            fbp_reconstruct(sino, angles, "ram-lak"),
            fbp_reconstruct(sino, angles, "hann"),
            sart_reconstruct(A, sino, n, n_iter=20),
            cgls_reconstruct(A, sino, n, n_iter=15, lam=0.5),
        ):
            self.assertEqual(rec.shape, clean.shape)
            self.assertLess(nrmse(clean, rec), 0.45)

    def test_validation(self):
        A, angles = radon_matrix(16, 8)
        sino = np.zeros((8, 16))
        with self.assertRaises(ValueError):
            radon_matrix(16, 0)
        with self.assertRaises(ValueError):
            sart_reconstruct(A, sino, 16, omega=2.5)
        with self.assertRaises(ValueError):
            cgls_reconstruct(A, sino, 16, lam=-0.1)


if __name__ == "__main__":
    unittest.main()

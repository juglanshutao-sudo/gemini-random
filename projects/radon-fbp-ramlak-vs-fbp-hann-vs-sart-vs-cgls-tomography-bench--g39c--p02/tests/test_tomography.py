import unittest
import numpy as np
from src.tomography import (
    make_shepp_phantom, build_radon_matrix,
    fbp_reconstruct, sart_reconstruct, cgls_reconstruct, rmse, pearson_corr,
)


class TestTomography(unittest.TestCase):
    def test_reconstructions(self):
        n = 24
        ph = make_shepp_phantom(n)
        A = build_radon_matrix(n, 36)
        sino = (A @ ph.ravel()).reshape(36, n)
        for rec in [
            fbp_reconstruct(sino, A, n, "ramlak"),
            fbp_reconstruct(sino, A, n, "hann"),
            sart_reconstruct(sino, A, n, n_iter=20),
            cgls_reconstruct(sino, A, n, n_iter=15, lam=0.2),
        ]:
            self.assertEqual(rec.shape, (n, n))
            self.assertGreater(pearson_corr(ph, rec), 0.75)
            self.assertLess(rmse(ph, rec), 0.25)

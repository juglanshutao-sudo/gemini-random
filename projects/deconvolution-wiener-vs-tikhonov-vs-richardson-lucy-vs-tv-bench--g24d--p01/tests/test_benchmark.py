import unittest
import numpy as np
from src.benchmark import (
    make_gaussian_psf, make_piecewise_signal as make_test_signal, blur_circular,
    deconvolve_wiener, deconvolve_tikhonov, deconvolve_richardson_lucy,
    deconvolve_tv_admm, psnr, run_benchmark
)


class TestDeconvolutionBenchmark(unittest.TestCase):
    def test_methods_improve_psnr_over_blurred_observation(self):
        truth = make_test_signal(256)
        psf = make_gaussian_psf(25, 2.5)
        rng = np.random.default_rng(7)
        y = blur_circular(truth, psf) + rng.normal(0.0, 0.02, size=len(truth))
        base = psnr(truth, y)
        self.assertGreater(psnr(truth, deconvolve_wiener(y, psf, 0.002)), base + 2.0)
        self.assertGreater(psnr(truth, deconvolve_tikhonov(y, psf, 0.015)), base + 2.0)
        self.assertGreater(psnr(truth, deconvolve_richardson_lucy(y, psf, 35)), base + 2.0)
        self.assertGreater(psnr(truth, deconvolve_tv_admm(y, psf, 0.008, rho=1.5, n_iter=100)), base + 2.0)

    def test_richardson_lucy_preserves_positivity(self):
        truth = make_test_signal(128)
        psf = make_gaussian_psf(15, 2.0)
        y = blur_circular(truth, psf)
        est = deconvolve_richardson_lucy(y, psf, 20)
        self.assertTrue(np.all(est > 0.0))

    def test_benchmark_structure(self):
        _, res, _, _ = run_benchmark(seeds=(11, 23))
        self.assertEqual(len(res), 4)
        for reg in res.values():
            self.assertEqual(set(reg.keys()), {"Wiener", "Tikhonov-L2", "Richardson-Lucy", "TV-ADMM"})


if __name__ == "__main__":
    unittest.main()

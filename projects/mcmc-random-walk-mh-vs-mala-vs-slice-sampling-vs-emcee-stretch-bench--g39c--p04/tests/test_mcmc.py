import unittest
import numpy as np
from src.mcmc_samplers import (
    make_anisotropic_gaussian, effective_sample_size,
    run_rwmh, run_mala, run_slice_sampling, run_affine_stretch,
)


class TestMCMCSamplers(unittest.TestCase):
    def test_all_samplers_converge(self):
        logp, grad_logp, cov, _, _ = make_anisotropic_gaussian(3, kappa=5.0, seed=1)
        c1, a1 = run_rwmh(logp, 3, n_samples=800, burn=200, seed=2)
        c2, a2 = run_mala(logp, grad_logp, 3, n_samples=800, burn=200, seed=2)
        c3, a3 = run_slice_sampling(logp, 3, n_samples=300, burn=60, seed=2)
        c4, a4, _ = run_affine_stretch(logp, 3, n_samples=800, burn=200, seed=2)
        for ch in (c1, c2, c3, c4):
            self.assertLess(np.linalg.norm(np.mean(ch, axis=0)), 1.0)
            self.assertGreater(effective_sample_size(ch), 5.0)
        self.assertGreater(a1, 0.05)
        self.assertGreater(a2, 0.05)
        self.assertEqual(a3, 1.0)
        self.assertGreater(a4, 0.05)

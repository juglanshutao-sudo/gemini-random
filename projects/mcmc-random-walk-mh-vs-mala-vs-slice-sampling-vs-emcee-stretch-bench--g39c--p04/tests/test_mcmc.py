import unittest
import numpy as np
from src.mcmc_samplers import (
    make_anisotropic_gaussian, run_rwmh, run_mala, run_slice_sampling,
    run_affine_stretch, compute_min_ess, mahalanobis_mean_error,
)


class TestMCMC(unittest.TestCase):
    def test_all_samplers_and_mala_adaptation(self):
        lp, glp, scales = make_anisotropic_gaussian(3, cond=20.0)
        c1, a1 = run_rwmh(lp, 3, n_samples=400, burn_in=200, seed=0)
        c2, a2 = run_mala(lp, glp, 3, n_samples=400, burn_in=200, seed=0)
        c3, a3 = run_slice_sampling(lp, 3, n_samples=300, burn_in=100, seed=0)
        c4, a4 = run_affine_stretch(lp, 3, n_samples=400, burn_in=100, seed=0)
        # R1 P0 regression: MALA adapted acceptance rate must not be stuck at 0.98
        self.assertGreater(a2, 0.30)
        self.assertLess(a2, 0.85)
        for c in (c1, c2, c3, c4):
            self.assertGreater(compute_min_ess(c), 5.0)
            self.assertLess(mahalanobis_mean_error(c, scales), 1.5)

    def test_slice_shrinkage_exhaustion_restores_x(self):
        """R2 P0 regression: impossible target must restore original x instead of keeping rejected point."""
        calls = [0]
        def spiky_lp(x):
            calls[0] += 1
            if calls[0] == 1:
                return 0.0
            return -1e9  # every proposal rejected
        chain, _ = run_slice_sampling(spiky_lp, 2, n_samples=5, burn_in=0, seed=0)
        # All rows must remain equal to initial point
        self.assertTrue(np.allclose(chain, chain[0]))

    def test_nonfinite_log_prob_guard_and_validation(self):
        def nan_lp(x):
            return float("nan") if np.linalg.norm(x) > 0.1 else -0.5 * float(np.sum(x * x))
        chain, _ = run_rwmh(nan_lp, 2, n_samples=50, burn_in=10, seed=0)
        self.assertTrue(np.all(np.isfinite(chain)))
        with self.assertRaises(ValueError):
            run_rwmh(nan_lp, 0)
        with self.assertRaises(ValueError):
            run_mala(nan_lp, lambda x: -x, 2, step_size=-0.1)


if __name__ == "__main__":
    unittest.main()

import unittest, sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from vi_methods import (
    make_gaussian_target, make_banana_target,
    run_meanfield_advi, run_fullrank_advi, run_laplace, run_importance_sampling, run_metropolis_hastings,
)

class TestVIV2(unittest.TestCase):
    def test_meanfield_vs_fullrank_under_correlation(self):
        log_p, grad_p, hess_p, mu, cov = make_gaussian_target(4, 0.9)
        mf = run_meanfield_advi(grad_p, 4, steps=450, n_mc=16, seed=0)
        fr = run_fullrank_advi(grad_p, 4, steps=500, n_mc=16, seed=0)
        self.assertLess(np.mean(mf["std"]), 0.5)
        self.assertGreater(np.mean(fr["std"]), 0.85)

    def test_banana_laplace_fails_while_sampling_succeeds(self):
        log_b, grad_b, hess_b, mu_b, _ = make_banana_target(0.5)
        lap = run_laplace(log_b, grad_b, hess_b, 2)
        mh = run_metropolis_hastings(log_b, 2, steps=8000, burn=1000, step_scale=1.1, seed=1)
        is_res = run_importance_sampling(log_b, 2, n_samples=4000, prop_scale=3.0, seed=1)
        lap_err = float(np.linalg.norm(lap["mean"] - mu_b))
        mh_err = float(np.linalg.norm(mh["mean"] - mu_b))
        is_err = float(np.linalg.norm(is_res["mean"] - mu_b))
        self.assertGreater(lap_err, 1.5)
        self.assertLess(mh_err, lap_err * 0.5)
        self.assertLess(is_err, 0.5)
        self.assertGreater(mh["ess"], 50.0)
        self.assertGreater(is_res["ess"], 200.0)
        self.assertGreater(mh["accept_rate"], 0.1)

if __name__ == "__main__":
    unittest.main()

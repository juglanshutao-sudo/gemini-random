import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from vi_methods import make_gaussian_target, make_log_prob_gaussian, run_meanfield_advi, run_laplace, run_importance_sampling, run_metropolis_hastings

class TestVI(unittest.TestCase):
    def test_meanfield_underestimates_correlated_variance(self):
        mu, cov = make_gaussian_target(4, 0.85)
        log_p, grad_lp, hess_lp = make_log_prob_gaussian(mu, cov)
        advi = run_meanfield_advi(grad_lp, 4, steps=400, seed=1)
        lap = run_laplace(grad_lp, hess_lp, 4)
        self.assertLess(float(np.linalg.norm(lap["mean"] - mu)), 1e-4)
        self.assertLess(float(np.mean(advi["std"])), 0.75)  # known MFVI variance collapse

if __name__ == "__main__":
    unittest.main()

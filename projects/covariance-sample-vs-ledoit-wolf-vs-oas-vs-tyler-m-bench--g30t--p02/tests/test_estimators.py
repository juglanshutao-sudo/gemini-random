import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from estimators import sample_covariance, ledoit_wolf_covariance, oas_covariance, tyler_m_covariance
from benchmark import make_true_covariance, sample_data, shape_frob_error, steins_loss


class TestCovarianceEstimators(unittest.TestCase):
    def test_psd_symmetry_and_zero_tie_stability(self):
        cov = make_true_covariance(15)
        X = sample_data(cov, 40, "gaussian_high_dim", np.random.default_rng(1))
        # Inject exact median row to test quad==0 guard in Tyler
        X[0] = np.median(X, axis=0)
        for fn in [sample_covariance, ledoit_wolf_covariance, oas_covariance, tyler_m_covariance]:
            est = fn(X)
            self.assertTrue(np.allclose(est, est.T, atol=1e-8))
            self.assertGreaterEqual(np.linalg.eigvalsh(est)[0], -1e-8)
            self.assertTrue(np.isfinite(steins_loss(est, cov)))

    def test_oas_beats_sample_high_dim(self):
        cov = make_true_covariance(25)
        X = sample_data(cov, 35, "gaussian_high_dim", np.random.default_rng(42))
        self.assertLess(shape_frob_error(oas_covariance(X), cov), shape_frob_error(sample_covariance(X), cov))

    def test_tyler_beats_sample_on_outliers(self):
        cov = make_true_covariance(20)
        X = sample_data(cov, 100, "contaminated_outliers", np.random.default_rng(42))
        self.assertLess(shape_frob_error(tyler_m_covariance(X), cov), shape_frob_error(sample_covariance(X), cov) * 0.5)


if __name__ == "__main__":
    unittest.main()

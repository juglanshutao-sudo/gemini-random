import unittest
import numpy as np
from src.benchmark import generate_low_rank_matrix, solve_als, solve_soft_impute, solve_sgd, solve_iht, eval_test_rel_rmse


class TestMatrixCompletion(unittest.TestCase):
    def test_all_solvers_recover_dense_observation(self):
        rng = np.random.default_rng(42)
        M_true, M_noisy = generate_low_rank_matrix(30, 30, 3, 0.01, rng)
        mask = rng.random((30, 30)) < 0.65
        M_obs = np.where(mask, M_noisy, 0.0)
        for name, X in [
            ("ALS", solve_als(M_obs, mask, 3, lam=0.04, n_iter=20, seed=42)),
            ("Soft-Impute", solve_soft_impute(M_obs, mask, tau=0.25, n_iter=90)),
            ("SGD", solve_sgd(M_obs, mask, 3, lr=0.05, lam=0.02, n_epochs=180, seed=42)),
            ("IHT", solve_iht(M_obs, mask, 3, step=1.4, n_iter=60)),
        ]:
            err = eval_test_rel_rmse(M_true, X, mask)
            self.assertLess(err, 0.25, f"{name} failed to recover: {err}")


if __name__ == "__main__":
    unittest.main()

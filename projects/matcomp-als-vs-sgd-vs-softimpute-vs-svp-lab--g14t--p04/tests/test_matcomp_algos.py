import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from matcomp_algos import (
    als_complete,
    biased_sgd_complete,
    generate_low_rank,
    rmse_on_mask,
    soft_impute,
    soft_impute_cv,
    svp_complete,
)


class TestMatcompAlgos(unittest.TestCase):
    def test_low_rank_recovery_50pct(self):
        M_true, M_obs, mask = generate_low_rank(50, 40, rank=3, missing_rate=0.5, noise_sd=0.02, seed=0)
        for name, fn in [
            ("ALS", lambda: als_complete(M_obs, mask, rank=3, lam=0.05, max_iter=50, seed=0)),
            ("SGD", lambda: biased_sgd_complete(M_obs, mask, rank=3, lam=0.04, lr=0.04, epochs=90, seed=0)),
            ("Soft-Impute CV", lambda: soft_impute_cv(M_obs, mask, val_frac=0.15, n_grid=5, max_iter=100, seed=0)),
            ("SVP", lambda: svp_complete(M_obs, mask, rank=3, step_scale=0.9, max_eta=2.5, max_iter=120)),
        ]:
            M_hat = fn()
            err = rmse_on_mask(M_true, M_hat, ~mask)
            self.assertLess(err, 0.30, f"{name} RMSE too high: {err}")

    def test_als_unobserved_row_zeroed(self):
        M_true, M_obs, mask = generate_low_rank(20, 15, rank=2, missing_rate=0.4, noise_sd=0.01, seed=1)
        mask[0, :] = False
        M_obs[0, :] = 0.0
        M_hat = als_complete(M_obs, mask, rank=2, lam=0.05, max_iter=20, seed=0)
        np.testing.assert_allclose(M_hat[0, :], 0.0, atol=1e-12)

    def test_rmse_empty_mask_guard(self):
        A = np.ones((4, 4))
        self.assertEqual(rmse_on_mask(A, A * 2, np.zeros((4, 4), dtype=bool)), 0.0)


if __name__ == "__main__":
    unittest.main()

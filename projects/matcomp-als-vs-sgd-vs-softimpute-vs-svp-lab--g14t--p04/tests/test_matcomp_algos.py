import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from matcomp_algos import als_complete, biased_sgd_complete, generate_low_rank, rmse_on_mask, soft_impute, svp_complete


class TestMatcompAlgos(unittest.TestCase):
    def test_low_rank_recovery_50pct(self):
        M_true, M_obs, mask = generate_low_rank(50, 40, rank=3, missing_rate=0.5, noise_sd=0.02, seed=0)
        for name, fn in [
            ("ALS", lambda: als_complete(M_obs, mask, rank=3, lam=0.05, max_iter=50, seed=0)),
            ("SGD", lambda: biased_sgd_complete(M_obs, mask, rank=3, lam=0.03, lr=0.03, epochs=80, seed=0)),
            ("Soft-Impute", lambda: soft_impute(M_obs, mask, tau=1.0, max_iter=120)),
            ("SVP", lambda: svp_complete(M_obs, mask, rank=3, step_scale=0.9, max_iter=120)),
        ]:
            M_hat = fn()
            err = rmse_on_mask(M_true, M_hat, ~mask)
            self.assertLess(err, 0.35, f"{name} RMSE too high: {err}")


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nmf_solvers import hoyer_sparsity, nmf_hals, nmf_mu, nmf_pgd, truncated_svd_baseline


class TestNMFSolvers(unittest.TestCase):
    def test_exact_low_rank_recovery_and_nonnegativity(self):
        rng = np.random.default_rng(7)
        W0 = rng.exponential(1.0, size=(30, 4))
        H0 = rng.exponential(1.0, size=(4, 25))
        X = W0 @ H0
        for fn in (nmf_mu, nmf_hals, nmf_pgd):
            res = fn(X, rank=4, max_iter=150, seed=0)
            self.assertGreaterEqual(float(np.min(res["W"])), 0.0)
            self.assertGreaterEqual(float(np.min(res["H"])), 0.0)
            self.assertLess(res["rel_err"], 0.15)
        svd = truncated_svd_baseline(X, rank=4)
        self.assertLess(svd["rel_err"], 1e-10)
        self.assertGreaterEqual(hoyer_sparsity(W0), 0.0)


if __name__ == "__main__":
    unittest.main()

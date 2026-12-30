import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nmf_solvers import nmf_hals, nmf_mu, nmf_pgd, truncated_svd_baseline


class TestNMFSolversV2(unittest.TestCase):
    def test_recovery_and_validation(self):
        rng = np.random.default_rng(7)
        X = rng.exponential(1.0, size=(30, 4)) @ rng.exponential(1.0, size=(4, 25))
        for fn in (nmf_mu, nmf_hals, nmf_pgd):
            r = fn(X, 4, max_iter=100, seed=0, init="nndsvda")
            self.assertLess(r["rel_err"], 0.12)
        self.assertEqual(nmf_pgd(np.zeros((6, 5)), 2)["rel_err"], 0.0)
        with self.assertRaises(ValueError):
            nmf_mu(np.array([[1.0, np.nan]]), 1)
        with self.assertRaises(ValueError):
            truncated_svd_baseline(np.ones((4, 3)), 5)


if __name__ == "__main__":
    unittest.main()

import unittest
import numpy as np
from src.cca import RegularizedCCA


class TestCCAV2(unittest.TestCase):
    def test_synthetic_recovery_and_validation(self):
        rng = np.random.default_rng(7)
        z = rng.standard_normal((120, 2))
        X = z @ rng.standard_normal((2, 6)) + 0.1 * rng.standard_normal((120, 6))
        Y = z @ rng.standard_normal((2, 5)) + 0.1 * rng.standard_normal((120, 5))
        m = RegularizedCCA(n_components=2, reg_x=1e-3, reg_y=1e-3).fit(X, Y)
        self.assertGreater(m.corrs_[0], 0.9)
        self.assertEqual(m.effective_components_, 2)

        with self.assertRaises(ValueError):
            RegularizedCCA(reg_x=-0.1)
        with self.assertRaises(ValueError):
            RegularizedCCA().fit(X[:10], Y[:8])
        # Zero-variance view with reg=0 must not blow up
        Z0 = np.zeros((20, 3))
        m0 = RegularizedCCA(n_components=1, reg_x=0.0, reg_y=0.0).fit(Z0, Y[:20])
        self.assertTrue(np.all(np.isfinite(m0.corrs_)))


if __name__ == "__main__":
    unittest.main()

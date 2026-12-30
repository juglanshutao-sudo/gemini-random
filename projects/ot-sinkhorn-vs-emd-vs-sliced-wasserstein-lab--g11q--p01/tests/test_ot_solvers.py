import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ot_solvers import exact_emd_lp, sinkhorn_log, sliced_wasserstein_sq, pairwise_sq_euclidean, make_clouds


class TestOTSolvers(unittest.TestCase):
    def test_identical_clouds_zero_distance(self):
        X, _ = make_clouds("gaussian_shift", 20, 3, seed=1)
        C = pairwise_sq_euclidean(X, X)
        w_emd, _, merr = exact_emd_lp(C)
        self.assertLess(w_emd, 1e-10)
        self.assertLess(merr, 1e-10)
        raw_sw, scaled_sw = sliced_wasserstein_sq(X, X, n_projections=32, seed=0)
        self.assertLess(raw_sw, 1e-12)
        self.assertLess(scaled_sw, 1e-12)

    def test_sinkhorn_converges_toward_emd(self):
        X, Y = make_clouds("gaussian_shift", 30, 3, seed=7)
        C = pairwise_sq_euclidean(X, Y)
        w_emd, _, _ = exact_emd_lp(C)
        w_big, _, _, _ = sinkhorn_log(C, eps=0.5, max_iter=500)
        w_small, _, merr, _ = sinkhorn_log(C, eps=0.05 * float(np.median(C)), max_iter=2000, tol=1e-7)
        self.assertLess(merr, 1e-5)
        self.assertGreaterEqual(w_small, w_emd - 1e-6)
        self.assertLess(abs(w_small - w_emd), abs(w_big - w_emd))

    def test_input_guards(self):
        with self.assertRaises(ValueError):
            sinkhorn_log(np.ones((4, 4)), eps=0.0)
        with self.assertRaises(ValueError):
            exact_emd_lp(np.ones((3, 3)), a=np.array([0.5, 0.5, 0.5]))


if __name__ == "__main__":
    unittest.main()

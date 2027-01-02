import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ot_solvers import (
    exact_emd_lp,
    sinkhorn_log,
    sinkhorn_divergence_log,
    sliced_wasserstein_sq,
    pairwise_sq_euclidean,
    make_clouds,
)


class TestOTSolversV2(unittest.TestCase):
    def test_assignment_matches_highs_lp_exact(self):
        X, Y = make_clouds("gaussian_shift", 24, 3, seed=1)
        C = pairwise_sq_euclidean(X, Y)
        w_fast, _, merr_f = exact_emd_lp(C, use_assignment_fastpath=True)
        w_lp, _, merr_lp = exact_emd_lp(C, use_assignment_fastpath=False)
        self.assertLess(abs(w_fast - w_lp), 1e-11)
        self.assertLess(merr_f, 1e-12)
        self.assertLess(merr_lp, 1e-10)

    def test_non_uniform_rectangular_marginals(self):
        X, _ = make_clouds("gaussian_shift", 10, 3, seed=2)
        Y, _ = make_clouds("multimodal_mix", 14, 3, seed=3)
        C = pairwise_sq_euclidean(X, Y)
        a = np.linspace(1.0, 2.0, 10); a /= a.sum()
        b = np.linspace(2.0, 1.0, 14); b /= b.sum()
        w_lp, _, merr_lp = exact_emd_lp(C, a=a, b=b)
        w_s, _, merr_s, _, conv = sinkhorn_log(C, eps=0.05 * float(np.median(C)), a=a, b=b, max_iter=2500, tol=1e-6)
        self.assertTrue(conv)
        self.assertLess(merr_lp, 1e-9)
        self.assertLess(merr_s, 1e-6)
        self.assertGreaterEqual(w_s, w_lp - 1e-5)

    def test_sinkhorn_divergence_self_zero(self):
        X, _ = make_clouds("gaussian_shift", 20, 3, seed=5)
        div, merr, _, conv = sinkhorn_divergence_log(X, X, eps=0.5, max_iter=2000, tol=1e-7)
        self.assertTrue(conv)
        self.assertLess(div, 1e-10)
        self.assertLess(merr, 1e-7)

    def test_input_guards(self):
        C = np.ones((4, 4))
        with self.assertRaises(ValueError):
            sinkhorn_log(C, eps=0.0)
        with self.assertRaises(ValueError):
            sinkhorn_log(C, eps=0.1, a=np.array([0.5, 0.5, 0.5, 0.5]))
        with self.assertRaises(ValueError):
            sinkhorn_log(C, eps=0.1, a=np.array([-0.2, 0.4, 0.4, 0.4]))


if __name__ == "__main__":
    unittest.main()

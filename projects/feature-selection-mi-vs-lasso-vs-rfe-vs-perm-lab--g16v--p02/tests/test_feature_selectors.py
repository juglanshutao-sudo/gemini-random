import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from feature_selectors import (
    select_mutual_info,
    select_lasso_cd,
    select_rfe_ridge,
    select_permutation_krr,
    generate_regime_data,
)


class TestFeatureSelectors(unittest.TestCase):
    def test_linear_sparse_recovery(self):
        X, y, true_idx = generate_regime_data("linear_sparse", n=260, d=40, seed=101)
        sel_lasso, _ = select_lasso_cd(X, y, k=5)
        sel_rfe, _ = select_rfe_ridge(X, y, k=5, step=1)
        sel_mi, _ = select_mutual_info(X, y, k=5)
        self.assertEqual(set(sel_lasso.tolist()), set(true_idx.tolist()))
        self.assertEqual(set(sel_rfe.tolist()), set(true_idx.tolist()))
        self.assertGreaterEqual(len(set(sel_mi.tolist()) & set(true_idx.tolist())), 4)

    def test_nonlinear_perm_beats_linear_lasso(self):
        X, y, true_idx = generate_regime_data("nonlinear_interaction", n=260, d=40, seed=102)
        sel_perm, _ = select_permutation_krr(X, y, k=5, seed=102)
        sel_lasso, _ = select_lasso_cd(X, y, k=5)
        tp_perm = len(set(sel_perm.tolist()) & set(true_idx.tolist()))
        tp_lasso = len(set(sel_lasso.tolist()) & set(true_idx.tolist()))
        self.assertGreater(tp_perm, tp_lasso)

    def test_small_sample_and_k_bounds(self):
        X, y, _ = generate_regime_data("collinear_groups", n=24, d=12, seed=7)
        sel_perm, scores = select_permutation_krr(X, y, k=3, seed=7)
        self.assertEqual(len(sel_perm), 3)
        self.assertEqual(len(scores), 12)
        sel_zero, _ = select_rfe_ridge(X, y, k=0)
        self.assertEqual(len(sel_zero), 0)
        with self.assertRaises(ValueError):
            select_rfe_ridge(X, y, k=13)


if __name__ == "__main__":
    unittest.main()

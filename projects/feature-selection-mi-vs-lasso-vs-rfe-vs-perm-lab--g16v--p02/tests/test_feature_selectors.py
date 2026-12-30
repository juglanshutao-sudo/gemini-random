import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from feature_selectors import (
    support_f1,
    select_mutual_info,
    select_lasso_cd,
    select_rfe_ridge,
    select_permutation_krr,
    generate_fs_regime,
)


class TestFeatureSelectors(unittest.TestCase):
    def test_linear_sparse_recovery(self):
        Xtr, ytr, _, _, supp = generate_fs_regime("linear_sparse", 7, n_train=260, n_test=100, d=30)
        Xtr = (Xtr - Xtr.mean(0)) / (Xtr.std(0) + 1e-8)
        sel_lasso, _ = select_lasso_cd(Xtr, ytr, k=5)
        sel_rfe, _ = select_rfe_ridge(Xtr, ytr, k=5)
        self.assertGreaterEqual(support_f1(sel_lasso, supp), 0.8)
        self.assertGreaterEqual(support_f1(sel_rfe, supp), 0.8)

    def test_nonlinear_perm_beats_linear_lasso(self):
        Xtr, ytr, _, _, supp = generate_fs_regime("nonlinear_interaction", 11, n_train=280, n_test=100, d=25)
        Xtr = (Xtr - Xtr.mean(0)) / (Xtr.std(0) + 1e-8)
        sel_lasso, _ = select_lasso_cd(Xtr, ytr, k=5)
        sel_perm, _ = select_permutation_krr(Xtr, ytr, k=5, seed=11)
        self.assertGreaterEqual(support_f1(sel_perm, supp), support_f1(sel_lasso, supp))


if __name__ == "__main__":
    unittest.main()

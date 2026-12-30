import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from imbalance_algos import (
    _sigmoid,
    expected_calibration_error,
    f1_score_binary,
    fit_focal_loss_gd,
    fit_logistic_gd,
    generate_imbalanced,
    pr_auc_score,
    smote_oversample,
    tune_f1_threshold,
)


class TestImbalanceAlgos(unittest.TestCase):
    def test_smote_balances_classes(self):
        Xtr, ytr, _, _ = generate_imbalanced(n_total=600, ratio=15, seed=0)
        Xs, ys = smote_oversample(Xtr, ytr, k_neighbors=5, seed=0)
        self.assertEqual(int(np.sum(ys == 1)), int(np.sum(ys == 0)))

    def test_threshold_tuned_beats_baseline_f1_and_keeps_low_ece(self):
        Xtr, ytr, Xte, yte = generate_imbalanced(n_total=2000, ratio=40, seed=1)
        w, b = fit_logistic_gd(Xtr, ytr)
        p_te = _sigmoid(Xte @ w + b)
        p_tr = _sigmoid(Xtr @ w + b)
        thr = tune_f1_threshold(ytr, p_tr)
        f1_base = f1_score_binary(yte, (p_te >= 0.5).astype(np.int64))
        f1_tuned = f1_score_binary(yte, (p_te >= thr).astype(np.int64))
        self.assertGreaterEqual(f1_tuned, f1_base)
        self.assertLess(expected_calibration_error(yte, p_te), 0.05)
        self.assertGreater(pr_auc_score(yte, p_te), 0.45)

    def test_focal_loss_trains_cleanly(self):
        Xtr, ytr, Xte, yte = generate_imbalanced(n_total=1200, ratio=20, seed=2)
        wf, bf = fit_focal_loss_gd(Xtr, ytr)
        pf = _sigmoid(Xte @ wf + bf)
        self.assertGreater(pr_auc_score(yte, pf), 0.50)


if __name__ == "__main__":
    unittest.main()

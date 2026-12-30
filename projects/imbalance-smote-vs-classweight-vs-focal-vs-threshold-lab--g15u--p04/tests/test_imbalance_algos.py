import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from imbalance_algos import (
    _sigmoid,
    pr_auc_score,
    f1_score_binary,
    expected_calibration_error,
    fit_logistic_gd,
    focal_loss_dz,
    fit_focal_loss_gd,
    smote_oversample,
    tune_f1_threshold,
    generate_imbalanced,
)


class TestImbalanceAlgos(unittest.TestCase):
    def test_focal_loss_exact_gradient_at_extreme_logits(self):
        # Verify analytically cancelled derivative matches finite differences even at |z|=20
        gamma, alpha = 2.0, 0.75
        def loss_fn(z_val, y_val):
            y_sign = 1.0 if y_val == 1.0 else -1.0
            p = 1.0 / (1.0 + np.exp(-z_val))
            pt = p if y_val == 1.0 else (1.0 - p)
            log_pt = -np.logaddexp(0.0, -y_sign * z_val)
            at = alpha if y_val == 1.0 else (1.0 - alpha)
            return -at * ((1.0 - pt) ** gamma) * log_pt

        eps = 1e-6
        for y_val in (0.0, 1.0):
            for z_val in (-20.0, -5.0, 0.0, 5.0, 20.0):
                fd = (loss_fn(z_val + eps, y_val) - loss_fn(z_val - eps, y_val)) / (2 * eps)
                exact = float(focal_loss_dz(np.array([z_val]), np.array([y_val]), gamma=gamma, alpha=alpha)[0])
                self.assertAlmostEqual(exact, fd, places=5)

    def test_smote_large_offset_no_cancellation(self):
        X_pos = np.array([[1e8, 0.0], [1e8 + 1.0, 0.0], [1e8 + 2.0, 0.0]])
        X_neg = np.zeros((20, 2))
        X = np.vstack([X_pos, X_neg])
        y = np.array([1, 1, 1] + [0] * 20)
        Xs, ys = smote_oversample(X, y, k_neighbors=2, seed=3)
        self.assertEqual(int(np.sum(ys == 1)), 20)
        syn = Xs[23:]
        self.assertTrue(np.all((syn[:, 0] >= 1e8) & (syn[:, 0] <= 1e8 + 2.0)))

    def test_pr_auc_invariant_under_tied_scores(self):
        s = np.array([0.5, 0.5, 0.5, 0.5])
        a1 = pr_auc_score(np.array([1, 0, 0, 0]), s)
        a2 = pr_auc_score(np.array([0, 0, 0, 1]), s)
        self.assertAlmostEqual(a1, 0.25, places=6)
        self.assertAlmostEqual(a1, a2, places=6)

    def test_threshold_tuning_improves_f1_without_ece_shift(self):
        Xtr, ytr, Xte, yte = generate_imbalanced(40, seed=42, n_total=3200)
        # Inner validation split (leak-free)
        n_val = len(ytr) // 4
        w, b = fit_logistic_gd(Xtr[n_val:], ytr[n_val:], steps=250)
        thr = tune_f1_threshold(ytr[:n_val], _sigmoid(Xtr[:n_val] @ w + b))
        p_te = _sigmoid(Xte @ w + b)
        f1_base = f1_score_binary(yte, (p_te >= 0.5).astype(int))
        f1_tuned = f1_score_binary(yte, (p_te >= thr).astype(int))
        self.assertGreaterEqual(f1_tuned, f1_base)
        self.assertLess(expected_calibration_error(yte, p_te), 0.05)


if __name__ == "__main__":
    unittest.main()

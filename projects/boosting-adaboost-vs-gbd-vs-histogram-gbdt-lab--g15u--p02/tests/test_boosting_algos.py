import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from boosting_algos import (
    AdaBoostClassifier,
    ExactGBDTClassifier,
    HistogramGBDTClassifier,
    BaggedTreesClassifier,
    generate_regime,
    roc_auc_score_binary,
    pr_auc_score_binary,
)


class TestBoostingAlgos(unittest.TestCase):
    def test_gbdt_solves_xor_interaction(self):
        Xtr, ytr, Xte, yte = generate_regime("checkerboard_xor", 7, n_train=420, n_test=220)
        ex = ExactGBDTClassifier(n_estimators=45, learning_rate=0.15, max_depth=2).fit(Xtr, ytr)
        hi = HistogramGBDTClassifier(n_estimators=45, learning_rate=0.15, max_depth=2, n_bins=32).fit(Xtr, ytr)
        self.assertGreater(roc_auc_score_binary(yte, ex.predict_proba(Xte)), 0.85)
        self.assertGreater(roc_auc_score_binary(yte, hi.predict_proba(Xte)), 0.85)

    def test_histogram_gbdt_discrete_boundary_parity(self):
        # Verify side='left' eliminates train-vs-predict boundary misrouting on discrete ties
        rng = np.random.default_rng(12)
        X = rng.integers(0, 5, size=(160, 2)).astype(float)
        y = ((X[:, 0] <= 2.0) & (X[:, 1] <= 2.0)).astype(int)
        hi = HistogramGBDTClassifier(n_estimators=20, learning_rate=0.25, max_depth=2, n_bins=5).fit(X, y)
        ex = ExactGBDTClassifier(n_estimators=20, learning_rate=0.25, max_depth=2).fit(X, y)
        self.assertGreater(roc_auc_score_binary(y, hi.predict_proba(X)), 0.99)
        self.assertAlmostEqual(roc_auc_score_binary(y, hi.predict_proba(X)), roc_auc_score_binary(y, ex.predict_proba(X)), places=3)

    def test_adaboost_degenerate_constant_feature_no_negative_alpha(self):
        X = np.ones((40, 3), dtype=float)
        y = np.array([0, 1] * 20)
        ab = AdaBoostClassifier(n_estimators=10).fit(X, y)
        self.assertEqual(len(ab.stumps), 0)
        probs = ab.predict_proba(X)
        np.testing.assert_allclose(probs, 0.5, atol=1e-12)

    def test_all_models_valid_probs_and_prauc(self):
        Xtr, ytr, Xte, yte = generate_regime("imbalanced_10to1", 11, n_train=300, n_test=160)
        for clf in [
            AdaBoostClassifier(n_estimators=25),
            ExactGBDTClassifier(n_estimators=25, max_depth=2),
            HistogramGBDTClassifier(n_estimators=25, max_depth=2),
            BaggedTreesClassifier(n_estimators=20, max_depth=2, seed=11),
        ]:
            clf.fit(Xtr, ytr)
            p = clf.predict_proba(Xte)
            self.assertEqual(p.shape, (160,))
            self.assertTrue(np.all((p >= 0.0) & (p <= 1.0)))
            self.assertGreaterEqual(pr_auc_score_binary(yte, p), 0.0)


if __name__ == "__main__":
    unittest.main()

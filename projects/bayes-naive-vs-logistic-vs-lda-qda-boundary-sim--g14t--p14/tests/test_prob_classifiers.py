import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from prob_classifiers import GaussianNB, LDAClassifier, LogisticRegressionIRLS, QDAClassifier, brier_and_logloss


class TestProbClassifiers(unittest.TestCase):
    def test_qda_wins_heteroscedastic_and_ece(self):
        rng = np.random.default_rng(1)
        X0 = rng.multivariate_normal([0.0, 0.0], [[2.0, 1.6], [1.6, 2.0]], 300)
        X1 = rng.multivariate_normal([0.0, 0.0], [[2.0, -1.6], [-1.6, 2.0]], 300)
        X = np.vstack([X0, X1])
        y = np.array([0] * 300 + [1] * 300)
        idx = rng.permutation(600)
        X_tr, y_tr, X_te, y_te = X[idx[:400]], y[idx[:400]], X[idx[400:]], y[idx[400:]]
        qda = QDAClassifier().fit(X_tr, y_tr)
        lda = LDAClassifier().fit(X_tr, y_tr)
        m_qda = brier_and_logloss(y_te, qda.predict_proba(X_te))
        m_lda = brier_and_logloss(y_te, lda.predict_proba(X_te))
        self.assertGreaterEqual(m_qda["accuracy"], 0.75)
        self.assertGreater(m_qda["accuracy"], m_lda["accuracy"] + 0.15)
        self.assertLess(m_qda["ece"], 0.15)

    def test_single_class_guard_and_collinear_features(self):
        X_bad = np.array([[1.0, 1.0], [2.0, 2.0]])
        for clf in [GaussianNB(), LDAClassifier(), QDAClassifier(), LogisticRegressionIRLS()]:
            with self.assertRaises(ValueError):
                clf.fit(X_bad, np.array([1, 1]))
        # Collinear features (rank-1 covariance) should not crash
        rng = np.random.default_rng(3)
        z = np.concatenate([rng.normal(-2, 0.5, 50), rng.normal(2, 0.5, 50)])
        X_col = np.column_stack([z, 2.0 * z])
        y = np.array([0] * 50 + [1] * 50)
        for clf in [LDAClassifier(), QDAClassifier()]:
            clf.fit(X_col, y, reg=0.0)
            self.assertGreater(brier_and_logloss(y, clf.predict_proba(X_col))["accuracy"], 0.95)


if __name__ == "__main__":
    unittest.main()

import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from prob_classifiers import GaussianNB, LDAClassifier, LogisticRegressionIRLS, QDAClassifier, brier_and_logloss


class TestProbClassifiers(unittest.TestCase):
    def test_qda_wins_heteroscedastic(self):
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

    def test_linear_separable_all_high(self):
        rng = np.random.default_rng(2)
        X = np.vstack([rng.normal(-2.0, 0.7, (150, 3)), rng.normal(2.0, 0.7, (150, 3))])
        y = np.array([0] * 150 + [1] * 150)
        for clf in [GaussianNB(), LDAClassifier(), QDAClassifier(), LogisticRegressionIRLS()]:
            clf.fit(X, y)
            m = brier_and_logloss(y, clf.predict_proba(X))
            self.assertGreater(m["accuracy"], 0.98)


if __name__ == "__main__":
    unittest.main()

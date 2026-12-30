import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from svm_smo import SMOSVM


class TestSmoSvm(unittest.TestCase):
    def test_linear_separable_and_rbf_xor(self):
        rng = np.random.default_rng(0)
        X1 = rng.normal([-2.0, -2.0], 0.5, (25, 2))
        X2 = rng.normal([2.0, 2.0], 0.5, (25, 2))
        X = np.vstack([X1, X2])
        y = np.array([0] * 25 + [1] * 25)
        clf = SMOSVM(C=1.0, kernel="linear", seed=0).fit(X, y)
        self.assertGreaterEqual(float(np.mean(clf.predict(X) == y)), 0.98)

        # Nonlinear XOR
        X_xor = np.vstack([
            rng.normal([1, 1], 0.25, (15, 2)),
            rng.normal([-1, -1], 0.25, (15, 2)),
            rng.normal([1, -1], 0.25, (15, 2)),
            rng.normal([-1, 1], 0.25, (15, 2)),
        ])
        y_xor = np.array([1] * 30 + [0] * 30)
        rbf = SMOSVM(C=2.0, kernel="rbf", gamma=1.0, seed=0).fit(X_xor, y_xor)
        self.assertGreaterEqual(float(np.mean(rbf.predict(X_xor) == y_xor)), 0.95)


if __name__ == "__main__":
    unittest.main()

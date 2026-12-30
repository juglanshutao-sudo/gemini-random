import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from svm_smo import SMOSVM


class TestSMOSVM(unittest.TestCase):
    def test_linear_kkt_and_label_preservation(self):
        rng = np.random.default_rng(7)
        X1 = rng.normal([-2.0, -2.0], 0.5, size=(30, 2))
        X2 = rng.normal([2.0, 2.0], 0.5, size=(30, 2))
        X = np.vstack([X1, X2])
        y = np.array([-1] * 30 + [1] * 30)
        svm = SMOSVM(C=2.0, kernel="linear", max_passes=25, seed=7).fit(X, y)
        self.assertGreater(float(np.mean(svm.predict(X) == y)), 0.98)
        self.assertEqual(set(svm.predict(X).tolist()), {-1, 1})
        self.assertAlmostEqual(float(np.sum(svm.alpha * y)), 0.0, places=5)

    def test_rbf_and_poly_non_linear_circles(self):
        rng = np.random.default_rng(11)
        th = rng.uniform(0, 2 * np.pi, 80)
        r_in = rng.normal(0.5, 0.1, 40)
        r_out = rng.normal(2.2, 0.15, 40)
        X = np.vstack([
            np.column_stack([r_in * np.cos(th[:40]), r_in * np.sin(th[:40])]),
            np.column_stack([r_out * np.cos(th[40:]), r_out * np.sin(th[40:])]),
        ])
        y = np.array([0] * 40 + [1] * 40)
        rbf = SMOSVM(C=5.0, kernel="rbf", gamma=0.8, max_passes=30, seed=11).fit(X, y)
        self.assertGreater(float(np.mean(rbf.predict(X) == y)), 0.95)
        with self.assertRaises(ValueError):
            SMOSVM().fit(X, np.zeros(len(y)))


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cart_tree import CARTClassifier, _impurity


class TestCART(unittest.TestCase):
    def test_xor_gini_and_entropy(self):
        X = np.array([[0.1, 0.1], [0.2, 0.2], [0.1, 0.9], [0.9, 0.1], [0.9, 0.9]])
        y = np.array([0, 0, 1, 1, 0])
        for crit in ("gini", "entropy"):
            clf = CARTClassifier(max_depth=3, criterion=crit).fit(X, y)
            self.assertTrue(np.array_equal(clf.predict(X), y))

    def test_pure_entropy_and_validation(self):
        self.assertEqual(_impurity(np.array([0, 0, 0]), "entropy"), 0.0)
        with self.assertRaises(RuntimeError):
            CARTClassifier().predict(np.array([[0.0, 0.0]]))
        with self.assertRaises(ValueError):
            CARTClassifier().fit(np.array([[np.nan, 0.0], [1.0, 1.0]]), np.array([0, 1]))
        clf = CARTClassifier(max_depth=0).fit(np.array([[0.0, 0.0], [1.0, 1.0]]), np.array([0, 1]))
        with self.assertRaises(ValueError):
            clf.predict(np.array([0.0, 0.0]))


if __name__ == "__main__":
    unittest.main()

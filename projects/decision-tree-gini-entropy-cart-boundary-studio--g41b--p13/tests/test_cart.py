import unittest
import numpy as np
from src.cart_tree import CARTClassifier


class TestCART(unittest.TestCase):
    def test_nonlinear_quadrant_classification(self):
        # Asymmetric XOR / L-shaped region where depth-1 split has positive gain
        X = np.array([[0, 0], [0, 0.2], [0, 1], [1, 0], [1, 1]], dtype=np.float64)
        y = np.array([0, 0, 1, 1, 0])
        for crit in ("gini", "entropy"):
            clf = CARTClassifier(max_depth=3, criterion=crit).fit(X, y)
            np.testing.assert_array_equal(clf.predict(X), y)


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from linear_models import fit_adaline, fit_logistic, fit_perceptron, fit_pocket, predict_linear


class TestLinearModels(unittest.TestCase):
    def test_separable_classification(self):
        X = np.array([[0.1, 0.2], [0.2, 0.1], [0.15, 0.25], [0.8, 0.9], [0.9, 0.8], [0.85, 0.75]])
        y = np.array([-1, -1, -1, 1, 1, 1])
        for fn in (fit_perceptron, fit_pocket, fit_adaline, fit_logistic):
            w = fn(X, y)
            self.assertTrue(np.array_equal(predict_linear(w, X), y))


if __name__ == "__main__":
    unittest.main()

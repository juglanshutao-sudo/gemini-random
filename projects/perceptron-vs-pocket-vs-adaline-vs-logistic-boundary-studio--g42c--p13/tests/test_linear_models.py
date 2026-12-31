import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from linear_models import fit_adaline, fit_logistic, fit_perceptron, fit_pocket, predict_linear


class TestLinearModels(unittest.TestCase):
    def test_separable_data_all_four_models(self):
        rng = np.random.default_rng(7)
        X1 = rng.normal([-2.0, -2.0], 0.4, size=(20, 2))
        X2 = rng.normal([2.0, 2.0], 0.4, size=(20, 2))
        X = np.vstack([X1, X2])
        y = np.array([-1.0] * 20 + [1.0] * 20)
        for fn in (fit_perceptron, fit_pocket, fit_adaline, fit_logistic):
            w = fn(X, y)
            acc = float(np.mean(predict_linear(X, w) == y))
            self.assertGreaterEqual(acc, 0.95)

    def test_unscaled_adaline_and_label_validation(self):
        X = np.array([[10.0, 20.0], [12.0, 18.0], [-10.0, -20.0], [-12.0, -18.0]])
        y = np.array([1.0, 1.0, -1.0, -1.0])
        w = fit_adaline(X, y, epochs=200, lr=0.05)
        self.assertTrue(np.all(np.isfinite(w)))
        with self.assertRaises(ValueError):
            fit_logistic(X, np.array([0.0, 1.0, 0.0, 1.0]))


if __name__ == "__main__":
    unittest.main()

import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from naive_bayes import MultinomialNB, BernoulliNB, ComplementNB

class TestNaiveBayesV2(unittest.TestCase):
    def test_all_three_models_generalize_and_alpha_guard(self):
        X_tr = np.array([[3, 2, 0, 0], [2, 3, 1, 0], [0, 0, 3, 2], [0, 1, 2, 3]], dtype=float)
        y_tr = np.array([0, 0, 1, 1])
        X_te = np.array([[4, 1, 0, 0], [0, 0, 4, 1]], dtype=float)
        for cls in (MultinomialNB, BernoulliNB, ComplementNB):
            m = cls(alpha=1.0).fit(X_tr, y_tr)
            self.assertEqual(m.predict(X_te).tolist(), [0, 1])
            with self.assertRaises(ValueError):
                cls(alpha=0.0)

if __name__ == "__main__":
    unittest.main()

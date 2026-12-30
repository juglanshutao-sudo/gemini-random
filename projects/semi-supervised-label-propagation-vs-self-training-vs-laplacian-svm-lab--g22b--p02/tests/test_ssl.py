import unittest, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ssl_methods import make_dataset, label_propagation, label_spreading, laplacian_svm, self_training_rbf, supervised_knn

class TestSSLV2(unittest.TestCase):
    def test_all_methods_accuracy_and_clamping(self):
        X, y = make_dataset("blobs", n=120, seed=4)
        mask = np.zeros(len(y), dtype=bool)
        mask[np.where(y == 0)[0][:6]] = True
        mask[np.where(y == 1)[0][:6]] = True
        lp = label_propagation(X, y, mask)
        self.assertTrue(np.array_equal(lp[mask], y[mask]))
        for fn in (label_propagation, label_spreading, laplacian_svm, self_training_rbf, supervised_knn):
            pred = fn(X, y, mask)
            self.assertEqual(len(pred), len(y))
            self.assertGreater(float(np.mean(pred[~mask] == y[~mask])), 0.80)

    def test_isolated_node_fallback_no_crash(self):
        X, y = make_dataset("blobs", n=40, seed=1)
        X[-1] = np.array([100.0, 100.0])
        mask = np.zeros(len(y), dtype=bool)
        mask[np.where(y == 0)[0][:4]] = True
        mask[np.where(y == 1)[0][:4]] = True
        pred = label_propagation(X, y, mask)
        self.assertIn(int(pred[-1]), (0, 1))

if __name__ == "__main__":
    unittest.main()

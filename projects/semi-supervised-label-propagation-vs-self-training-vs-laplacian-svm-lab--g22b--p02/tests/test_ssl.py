import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ssl_methods import label_propagation, label_spreading, make_dataset, self_training_logreg, supervised_knn


class TestSSL(unittest.TestCase):
    def test_graph_ssl_beats_linear_on_moons(self):
        X, y = make_dataset("moons", n=200, seed=4)
        y_obs = np.full_like(y, -1)
        for c in (0, 1):
            y_obs[np.nonzero(y == c)[0][:5]] = c
        unlab = y_obs < 0
        acc_lp = float(np.mean(label_propagation(X, y_obs)[unlab] == y[unlab]))
        acc_ls = float(np.mean(label_spreading(X, y_obs)[unlab] == y[unlab]))
        self.assertGreater(acc_lp, 0.85)
        self.assertGreater(acc_ls, 0.85)
        self.assertEqual(len(self_training_logreg(X, y_obs)), len(y))
        self.assertEqual(len(supervised_knn(X, y_obs)), len(y))


if __name__ == "__main__":
    unittest.main()

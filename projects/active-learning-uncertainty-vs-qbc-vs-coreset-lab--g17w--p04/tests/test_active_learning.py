import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from active_learning import _fit_rbf_logistic, make_al_dataset, select_batch


class TestActiveLearningV2(unittest.TestCase):
    def test_all_strategies_select_unique_valid_pool_indices(self):
        Xp, yp, _, _ = make_al_dataset("concentric_rings", n_pool=80, n_test=20, seed=1)
        centers = Xp[:16]
        labeled = list(range(10))
        unlabeled = list(range(10, 80))
        for s in ("Random", "Margin Uncertainty", "QBC (Committee)", "Greedy k-Center Coreset"):
            picked = select_batch(s, Xp, labeled, yp[labeled], unlabeled, centers, batch_size=5, seed=7)
            self.assertEqual(len(picked), 5)
            self.assertEqual(len(set(picked)), 5)
            self.assertTrue(all(i in unlabeled for i in picked))

    def test_edge_cases_empty_labeled_single_class_and_gamma(self):
        Xp, yp, _, _ = make_al_dataset("concentric_rings", n_pool=30, n_test=10, seed=2)
        centers = Xp[:8]
        # Empty labeled_idx should not crash
        for s in ("Margin Uncertainty", "QBC (Committee)", "Greedy k-Center Coreset"):
            p = select_batch(s, Xp, [], np.array([]), list(range(30)), centers, batch_size=4, seed=1)
            self.assertEqual(len(p), 4)
        # Single-class labeled_idx should not collapse
        p_sc = select_batch("QBC (Committee)", Xp, [0, 1, 2], np.zeros(3), list(range(3, 30)), centers, batch_size=4, seed=1)
        self.assertEqual(len(p_sc), 4)
        # Negative gamma must raise ValueError
        with self.assertRaises(ValueError):
            _fit_rbf_logistic(Xp[:6], yp[:6], centers, gamma=-1.0)


if __name__ == "__main__":
    unittest.main()

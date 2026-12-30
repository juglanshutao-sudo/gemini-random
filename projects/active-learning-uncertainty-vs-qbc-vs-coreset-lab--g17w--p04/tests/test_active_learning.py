import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from active_learning import select_batch, generate_al_dataset


class TestActiveLearning(unittest.TestCase):
    def test_all_strategies_select_unique_valid_pool_indices(self):
        rng = np.random.default_rng(7)
        Xp, yp, _, _ = generate_al_dataset("concentric_rings", n_pool=120, n_test=60, seed=7)
        basis = Xp[:24]
        labeled = [0, 1, 2, 3, 4, 5]
        unlabeled = list(range(6, 120))
        for st in ["Random", "Margin Uncertainty", "QBC (Committee)", "Greedy k-Center Coreset"]:
            picked = select_batch(st, Xp, yp, labeled, unlabeled, basis, batch_size=5, rng=rng)
            self.assertEqual(len(picked), 5)
            self.assertEqual(len(set(picked)), 5)
            self.assertTrue(all(i in unlabeled for i in picked))


if __name__ == "__main__":
    unittest.main()

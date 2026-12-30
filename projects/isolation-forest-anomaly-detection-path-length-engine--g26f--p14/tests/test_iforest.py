import random
import unittest
from src.iforest import IsolationForest, c_factor, compute_roc_auc


class TestIsolationForest(unittest.TestCase):
    def test_separates_injected_outliers_with_high_auc(self):
        rng = random.Random(2614)
        inliers = [(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) for _ in range(250)]
        outliers = [(rng.uniform(7.0, 10.0), rng.uniform(-10.0, -7.0)) for _ in range(20)]
        data = inliers + outliers
        labels = [0] * len(inliers) + [1] * len(outliers)

        clf = IsolationForest(n_trees=80, sample_size=128, seed=2614).fit(data)
        scores = clf.score_samples(data)
        auc = compute_roc_auc(labels, scores)
        self.assertGreater(auc, 0.98)
        self.assertGreater(min(scores[-20:]), sum(scores[:250]) / 250.0)
        self.assertGreater(c_factor(256), 9.0)


if __name__ == "__main__":
    unittest.main()

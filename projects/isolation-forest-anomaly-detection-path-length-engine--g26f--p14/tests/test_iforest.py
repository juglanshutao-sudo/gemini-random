import random
import unittest
from src.iforest import IsolationForest, c_factor, compute_roc_auc


class TestIsolationForestV2(unittest.TestCase):
    def test_separates_injected_outliers_with_high_auc(self):
        rng = random.Random(2614)
        inliers = [(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) for _ in range(250)]
        outliers = [(rng.uniform(7.0, 10.0), rng.uniform(-10.0, -7.0)) for _ in range(20)]
        data = inliers + outliers
        labels = [0] * len(inliers) + [1] * len(outliers)
        clf = IsolationForest(n_trees=80, sample_size=128, seed=2614).fit(data)
        scores = clf.score_samples(data)
        self.assertGreater(compute_roc_auc(labels, scores), 0.98)
        self.assertGreater(c_factor(256), 9.0)

    def test_validation_guards(self):
        with self.assertRaises(ValueError):
            IsolationForest(sample_size=0)
        with self.assertRaises(ValueError):
            IsolationForest().fit([[]])
        clf = IsolationForest(n_trees=10, sample_size=8).fit([(0.0, 0.0)] * 10)
        with self.assertRaises(ValueError):
            clf.anomaly_score([0.0])
        with self.assertRaises(ValueError):
            clf.anomaly_score([float("nan"), 0.0])
        with self.assertRaises(ValueError):
            compute_roc_auc([0, 1, 1], [0.1, 0.9])


if __name__ == "__main__":
    unittest.main()

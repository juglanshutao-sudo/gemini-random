import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from anomaly_lab import (
    generate_anomaly_dataset,
    score_mahalanobis,
    score_robust_mahalanobis,
    score_iforest,
    score_lof,
    score_ocsvm,
    roc_auc_pure,
    pr_auc_pure,
    evaluate_detector,
)


class TestAnomalyLabV2(unittest.TestCase):
    def test_lof_dominates_multi_density_local(self):
        X, y = generate_anomaly_dataset("multi_density_local", seed=5)
        pr_lof = evaluate_detector(score_lof(X), y)["pr_auc"]
        pr_mah = evaluate_detector(score_mahalanobis(X), y)["pr_auc"]
        self.assertGreater(pr_lof, 0.80)
        self.assertGreater(pr_lof, pr_mah + 0.3)

    def test_robust_mahalanobis_beats_classical_on_global_elliptical(self):
        X, y = generate_anomaly_dataset("global_elliptical", seed=7)
        pr_rob = evaluate_detector(score_robust_mahalanobis(X), y)["pr_auc"]
        pr_if = evaluate_detector(score_iforest(X, seed=7), y)["pr_auc"]
        self.assertGreater(pr_rob, 0.95)
        self.assertGreater(pr_if, 0.85)

    def test_mahalanobis_fails_nonconvex_ring(self):
        X, y = generate_anomaly_dataset("nonconvex_ring", seed=5)
        pr_mah = evaluate_detector(score_mahalanobis(X), y)["pr_auc"]
        pr_lof = evaluate_detector(score_lof(X), y)["pr_auc"]
        pr_svm = evaluate_detector(score_ocsvm(X), y)["pr_auc"]
        self.assertLess(pr_mah, 0.20)
        self.assertGreater(pr_lof, 0.80)
        self.assertGreater(pr_svm, pr_mah + 0.3)

    def test_tie_invariant_metrics_and_guards(self):
        s = [0.5, 0.5, 0.5, 0.5]
        self.assertAlmostEqual(roc_auc_pure([1, 0, 1, 0], s), 0.5, places=6)
        self.assertAlmostEqual(roc_auc_pure([0, 1, 0, 1], s), 0.5, places=6)
        self.assertAlmostEqual(pr_auc_pure([1, 0, 1, 0], s), 0.5, places=6)
        self.assertAlmostEqual(pr_auc_pure([0, 1, 0, 1], s), 0.5, places=6)
        X, _ = generate_anomaly_dataset("global_elliptical", 20, 4, seed=1)
        with self.assertRaises(ValueError):
            score_ocsvm(X, nu=0.0)
        with self.assertRaises(ValueError):
            score_ocsvm(X, nu=1.5)
        with self.assertRaises(ValueError):
            score_mahalanobis(X[:1])


if __name__ == "__main__":
    unittest.main()

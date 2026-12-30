import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from anomaly_lab import (
    generate_anomaly_dataset,
    score_mahalanobis,
    score_iforest,
    score_lof,
    score_ocsvm,
    evaluate_detector,
)


class TestAnomalyLab(unittest.TestCase):
    def test_lof_dominates_multi_density_local(self):
        X, y = generate_anomaly_dataset("multi_density_local", seed=5)
        pr_lof = evaluate_detector(score_lof(X), y)["pr_auc"]
        pr_mah = evaluate_detector(score_mahalanobis(X), y)["pr_auc"]
        self.assertGreater(pr_lof, 0.80)
        self.assertGreater(pr_lof, pr_mah + 0.3)

    def test_mahalanobis_fails_nonconvex_ring(self):
        X, y = generate_anomaly_dataset("nonconvex_ring", seed=5)
        pr_mah = evaluate_detector(score_mahalanobis(X), y)["pr_auc"]
        pr_svm = evaluate_detector(score_ocsvm(X), y)["pr_auc"]
        self.assertLess(pr_mah, 0.20)
        pr_lof = evaluate_detector(score_lof(X), y)["pr_auc"]
        self.assertGreater(pr_lof, 0.80)
        self.assertGreater(pr_svm, pr_mah + 0.3)


if __name__ == "__main__":
    unittest.main()

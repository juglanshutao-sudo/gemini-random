import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from boosting_algos import (
    AdaBoostClassifier,
    BaggedTreesClassifier,
    ExactGBDTClassifier,
    HistogramGBDTClassifier,
    generate_dataset,
    roc_auc_score_binary,
)


class TestBoostingAlgos(unittest.TestCase):
    def test_gbdt_solves_xor_interaction(self):
        Xtr, ytr, Xte, yte = generate_dataset("checkerboard_xor", n_train=320, n_test=200, seed=0)
        ex = ExactGBDTClassifier(n_estimators=40, max_depth=2, lr=0.15).fit(Xtr, ytr)
        hg = HistogramGBDTClassifier(n_estimators=40, max_depth=2, lr=0.15, n_bins=32).fit(Xtr, ytr)
        self.assertGreater(roc_auc_score_binary(yte, ex.predict_proba(Xte)), 0.80)
        self.assertGreater(roc_auc_score_binary(yte, hg.predict_proba(Xte)), 0.80)

    def test_all_models_valid_probs(self):
        Xtr, ytr, Xte, yte = generate_dataset("label_noise_15pct", n_train=200, n_test=100, seed=1)
        for clf in [
            AdaBoostClassifier(25),
            ExactGBDTClassifier(25),
            HistogramGBDTClassifier(25),
            BaggedTreesClassifier(15, seed=0),
        ]:
            clf.fit(Xtr, ytr)
            p = clf.predict_proba(Xte)
            self.assertTrue((p >= 0.0).all() and (p <= 1.0).all())
            self.assertGreater(roc_auc_score_binary(yte, p), 0.70)


if __name__ == "__main__":
    unittest.main()

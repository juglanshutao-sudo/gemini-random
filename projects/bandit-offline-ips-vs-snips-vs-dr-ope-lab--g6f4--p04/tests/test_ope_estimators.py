import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ope_estimators import eval_dm, eval_dr, eval_ips, eval_snips, eval_switch_dr, generate_ope_dataset


class TestOPEEstimators(unittest.TestCase):
    def test_dr_unbiased_when_model_biased_under_good_overlap(self):
        errs_dm, errs_dr = [], []
        for s in range(25):
            ds = generate_ope_dataset(n=1500, log_temp=1.5, model_bias=0.15, seed=s)
            errs_dm.append(eval_dm(ds) - ds["true_value"])
            errs_dr.append(eval_dr(ds) - ds["true_value"])
        self.assertLess(abs(np.mean(errs_dr)), 0.02)
        self.assertGreater(abs(np.mean(errs_dm)), 0.10)

    def test_switch_dr_reduces_variance_under_low_overlap(self):
        errs_ips, errs_sw = [], []
        for s in range(25):
            ds = generate_ope_dataset(n=1500, log_temp=0.35, model_bias=0.02, seed=s)
            errs_ips.append(eval_ips(ds) - ds["true_value"])
            errs_sw.append(eval_switch_dr(ds, tau=10.0) - ds["true_value"])
        self.assertLess(np.sqrt(np.mean(np.square(errs_sw))), np.sqrt(np.mean(np.square(errs_ips))))


if __name__ == "__main__":
    unittest.main()

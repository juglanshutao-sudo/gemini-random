import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ope_estimators import eval_dm, eval_dr, eval_ips, eval_snips, eval_switch_dr, generate_ope_dataset


class TestOPEEstimators(unittest.TestCase):
    def test_dr_exact_unbiasedness_on_unclipped_rewards(self):
        errs_dm, errs_dr = [], []
        for s in range(60):
            ds = generate_ope_dataset(n=1500, log_temp=1.5, model_mode="crossfit_ridge", model_bias=0.15, seed=s)
            errs_dm.append(eval_dm(ds) - ds["true_value"])
            errs_dr.append(eval_dr(ds) - ds["true_value"])
        self.assertLess(abs(np.mean(errs_dr)), 0.008)
        self.assertGreater(abs(np.mean(errs_dm)), 0.05)

    def test_switch_dr_limits_and_variance_reduction(self):
        ds = generate_ope_dataset(n=1000, log_temp=0.45, model_mode="crossfit_ridge", seed=7)
        self.assertAlmostEqual(eval_switch_dr(ds, tau=0.0), eval_dm(ds), places=10)
        self.assertAlmostEqual(eval_switch_dr(ds, tau=1e9), eval_dr(ds), places=10)
        errs_ips, errs_sw = [], []
        for s in range(40):
            d = generate_ope_dataset(n=1200, log_temp=0.45, model_mode="crossfit_ridge", model_bias=0.0, seed=500 + s)
            errs_ips.append(eval_ips(d) - d["true_value"])
            errs_sw.append(eval_switch_dr(d, tau=10.0) - d["true_value"])
        self.assertLess(np.sqrt(np.mean(np.square(errs_sw))), np.sqrt(np.mean(np.square(errs_ips))))


if __name__ == "__main__":
    unittest.main()

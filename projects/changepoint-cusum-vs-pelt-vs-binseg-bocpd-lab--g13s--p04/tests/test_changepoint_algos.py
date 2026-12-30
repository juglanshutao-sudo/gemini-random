import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from changepoint_algos import pelt_detect, binseg_detect, cusum_online, bocpd_online, f1_within_margin, evaluate_detections, make_series


class TestChangepointAlgos(unittest.TestCase):
    def test_mean_and_variance_shift_detection(self):
        xm, tm = make_series("mean_shift", seed=2)
        self.assertGreaterEqual(f1_within_margin(tm, pelt_detect(xm, penalty=18.0), margin=12), 0.95)
        self.assertGreaterEqual(f1_within_margin(tm, binseg_detect(xm, penalty=18.0), margin=12), 0.95)
        self.assertGreaterEqual(f1_within_margin(tm, bocpd_online(xm), margin=14), 0.8)

        xv, tv = make_series("variance_shift", seed=2)
        self.assertGreaterEqual(f1_within_margin(tv, pelt_detect(xv, penalty=18.0, model="normal"), margin=12), 0.95)

    def test_shift_invariance_large_offset(self):
        xm, _ = make_series("mean_shift", seed=4)
        self.assertEqual(pelt_detect(xm, penalty=18.0), pelt_detect(xm + 1e6, penalty=18.0))
        self.assertEqual(binseg_detect(xm, penalty=18.0), binseg_detect(xm + 1e6, penalty=18.0))

    def test_cusum_strict_causality(self):
        xm, _ = make_series("mean_shift", seed=5)
        cps_orig = cusum_online(xm, threshold=7.0, drift=0.5, warmup=20)
        self.assertTrue(len(cps_orig) >= 1)
        t_first = cps_orig[0]
        # Perturbing future samples after t_first must NOT change any detection <= t_first
        xm_mod = xm.copy()
        xm_mod[t_first + 1:] = 999.0
        cps_mod = cusum_online(xm_mod, threshold=7.0, drift=0.5, warmup=20)
        self.assertEqual([c for c in cps_mod if c <= t_first], [c for c in cps_orig if c <= t_first])

    def test_bocpd_truncation_and_empty_series(self):
        rng = np.random.default_rng(0)
        long_x = rng.normal(0.0, 1.0, 350)
        cps = bocpd_online(long_x, hazard=1e-4, max_run_len=120)
        self.assertIsInstance(cps, list)
        self.assertEqual(pelt_detect(np.array([])), [])
        self.assertEqual(cusum_online(np.array([1.0, 2.0])), [])
        ev = evaluate_detections([], [], margin=10)
        self.assertEqual(ev["f1"], 1.0)


if __name__ == "__main__":
    unittest.main()

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from changepoint_algos import pelt_detect, binseg_detect, cusum_online, bocpd_online, f1_within_margin, generate_series


class TestChangePointAlgos(unittest.TestCase):
    def test_mean_and_variance_shift_detection(self):
        xm, cps = generate_series("mean_shift", seed=3)
        self.assertGreater(f1_within_margin(cps, pelt_detect(xm, 18.0, 10, "normal"), 14), 0.8)
        self.assertGreater(f1_within_margin(cps, binseg_detect(xm, 18.0, 10, "normal"), 14), 0.8)
        self.assertGreater(f1_within_margin(cps, cusum_online(xm, 7.0, 0.5), 14), 0.6)

        xv, cpsv = generate_series("variance_shift", seed=3)
        self.assertGreater(f1_within_margin(cpsv, pelt_detect(xv, 18.0, 10, "normal"), 14), 0.8)
        self.assertGreater(f1_within_margin(cpsv, bocpd_online(xv, 1.0 / 100.0, 0.45), 14), 0.5)


if __name__ == "__main__":
    unittest.main()

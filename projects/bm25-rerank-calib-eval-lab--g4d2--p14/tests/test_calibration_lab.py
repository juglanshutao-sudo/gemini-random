import sys, pathlib, unittest
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from calibration_lab import brier_score, expected_calibration_error, fit_platt_scaling, run_benchmark


class TestCalibrationLabV2(unittest.TestCase):
    def test_validation_and_regularized_platt(self):
        with self.assertRaises(ValueError): brier_score([], [])
        with self.assertRaises(ValueError): expected_calibration_error([-0.1, 0.5], [0, 1])
        a, b = fit_platt_scaling(np.array([1.0, 2.0, 3.0]), np.ones(3))
        self.assertTrue(abs(b) < 10.0)
        res = run_benchmark(seed=42)
        self.assertLess(res["methods"]["platt_scaling"]["ece"], res["methods"]["raw_sigmoid"]["ece"] * 0.5)


if __name__ == "__main__":
    unittest.main()

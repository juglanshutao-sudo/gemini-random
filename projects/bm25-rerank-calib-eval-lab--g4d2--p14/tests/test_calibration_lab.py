import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from calibration_lab import run_benchmark


class TestCalibrationLab(unittest.TestCase):
    def test_platt_improves_over_raw_sigmoid(self):
        res = run_benchmark(seed=42)
        raw = res["methods"]["raw_sigmoid"]
        platt = res["methods"]["platt_scaling"]
        self.assertLess(platt["ece"], raw["ece"] * 0.5)
        self.assertLess(platt["brier"], raw["brier"])


if __name__ == "__main__":
    unittest.main()

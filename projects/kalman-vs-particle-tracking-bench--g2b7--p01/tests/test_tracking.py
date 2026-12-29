import math, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import tracking_bench as tb

class TestTrackingBench(unittest.TestCase):
    def test_wrap_angle(self):
        self.assertAlmostEqual(tb.wrap_angle(3.5 * math.pi), -0.5 * math.pi, places=6)
        self.assertAlmostEqual(tb.wrap_angle(-3.5 * math.pi), 0.5 * math.pi, places=6)

    def test_symmetric_bimodal_benchmark_and_ukf_stability(self):
        summary, _, _, _ = tb.run_benchmark(n_mc=12, n_particles=1000, seed=20261230)
        for m in ("ekf", "ukf", "pf"):
            self.assertTrue(math.isfinite(summary["methods"][m]["median_rmse_post_m"]))
            self.assertLess(summary["methods"][m]["median_rmse_post_m"], 30.0)
        self.assertLessEqual(summary["methods"]["pf"]["p90_rmse_post_m"], summary["methods"]["ekf"]["p90_rmse_post_m"] + 3.0)

if __name__ == "__main__":
    unittest.main()

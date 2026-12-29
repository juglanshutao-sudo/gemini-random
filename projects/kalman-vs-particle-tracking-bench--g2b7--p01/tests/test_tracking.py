import math, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import tracking_bench as tb

class TestTrackingBench(unittest.TestCase):
    def test_wrap_angle(self):
        self.assertAlmostEqual(tb.wrap_angle(3.5 * math.pi), -0.5 * math.pi, places=6)
        self.assertAlmostEqual(tb.wrap_angle(-3.5 * math.pi), 0.5 * math.pi, places=6)

    def test_pf_beats_ekf_on_bimodal_track(self):
        summary, _, _, _ = tb.run_benchmark(n_mc=8, n_particles=800, seed=1234)
        self.assertLess(summary["methods"]["pf"]["median_rmse_post_m"], summary["methods"]["ekf"]["median_rmse_post_m"])
        self.assertLessEqual(summary["methods"]["pf"]["track_loss_rate"], summary["methods"]["ekf"]["track_loss_rate"])

if __name__ == "__main__":
    unittest.main()

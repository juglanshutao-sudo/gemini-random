import unittest
import numpy as np
from bandit_lab import BanditEnv, SlidingWindowTS, DiscountedTS, run_benchmark


class TestBanditLab(unittest.TestCase):
    def test_determinism_and_bounds(self):
        e1 = BanditEnv(k=6, horizon=200, regime="abrupt_switch", seed=7)
        e2 = BanditEnv(k=6, horizon=200, regime="abrupt_switch", seed=7)
        self.assertTrue(np.allclose(e1.probs_schedule, e2.probs_schedule))
        self.assertTrue(np.all(e1.probs_schedule >= 0.02))
        self.assertTrue(np.all(e1.probs_schedule <= 0.98))

    def test_sliding_window_exact_size(self):
        ag = SlidingWindowTS(k=4, window=15, seed=1)
        for i in range(40):
            arm = ag.select()
            ag.update(arm, float(i % 2))
        self.assertEqual(len(ag.history), 15)
        self.assertAlmostEqual(float(np.sum(ag.alpha - 1.0) + np.sum(ag.beta - 1.0)), 15.0, places=6)

    def test_discounted_ts_beats_stationary_ts_on_abrupt_switch(self):
        res = run_benchmark(k=6, horizon=1200, seeds=[1, 2, 3])
        dts_vs_ts = res["regimes"]["abrupt_switch"]["comparison"]["discounted_ts_vs_ts_pct"]
        self.assertGreater(dts_vs_ts, 20.0)
        for reg in ("stationary", "abrupt_switch", "sinusoidal_drift"):
            self.assertIn("comparison", res["regimes"][reg])


if __name__ == "__main__":
    unittest.main()

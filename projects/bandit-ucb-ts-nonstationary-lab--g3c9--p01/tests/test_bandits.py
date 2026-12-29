import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bandits import AbruptShiftEnv, SinusoidalDriftEnv, UCB1, DiscountedUCB, SlidingWindowUCB, ThompsonSampling, DiscountedTS, run_trial


class TestNonStationaryBandits(unittest.TestCase):
    def test_abrupt_nonstationary_policies_beat_stationary_ts(self):
        env = AbruptShiftEnv(horizon=2400, n_arms=6)
        r_ts, _ = run_trial(env, ThompsonSampling, {}, seed=42)
        r_ucb, _ = run_trial(env, UCB1, {"c": 1.0}, seed=42)
        r_ducb, _ = run_trial(env, DiscountedUCB, {"gamma": 0.993, "xi": 0.5}, seed=42)
        r_sw, _ = run_trial(env, SlidingWindowUCB, {"tau": 240, "xi": 0.5}, seed=42)
        r_dts, _ = run_trial(env, DiscountedTS, {"gamma": 0.993}, seed=42)
        self.assertLess(r_dts[-1], r_ts[-1] * 0.5)
        self.assertLess(r_dts[-1], r_ucb[-1] * 0.85)
        self.assertLess(r_sw[-1], r_ts[-1] * 0.65)
        self.assertLess(r_ducb[-1], r_ts[-1] * 0.75)

    def test_sinusoidal_dts_adapts(self):
        env = SinusoidalDriftEnv(horizon=2400, n_arms=6)
        r_ts, _ = run_trial(env, ThompsonSampling, {}, seed=7)
        r_dts, _ = run_trial(env, DiscountedTS, {"gamma": 0.993}, seed=7)
        self.assertLess(r_dts[-1], r_ts[-1] * 0.6)

    def test_results_artifacts_exist(self):
        res = Path(__file__).resolve().parent.parent / "results"
        self.assertTrue((res / "metrics.json").exists())
        self.assertTrue((res / "nonstationary_bandits.png").exists())
        data = json.loads((res / "metrics.json").read_text())
        self.assertEqual(len(data["results"]), 12)


if __name__ == "__main__":
    unittest.main()

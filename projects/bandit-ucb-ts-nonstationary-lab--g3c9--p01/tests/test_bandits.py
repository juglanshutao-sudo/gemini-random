import json
import math
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bandits import StationaryEnv, AbruptShiftEnv, SinusoidalDriftEnv, UCB1, DiscountedUCB, SlidingWindowUCB, ThompsonSampling, DiscountedTS, run_trial


class TestNonStationaryBanditsV2(unittest.TestCase):
    def test_stationary_forgetting_penalty_tradeoff(self):
        env = StationaryEnv(horizon=2400, n_arms=6)
        seeds = list(range(10, 18))
        ts_mean = np.mean([run_trial(env, ThompsonSampling, {}, s)[0][-1] for s in seeds])
        dts_mean = np.mean([run_trial(env, DiscountedTS, {"gamma": 0.995}, s)[0][-1] for s in seeds])
        sw_mean = np.mean([run_trial(env, SlidingWindowUCB, {"tau": 200, "xi": 0.6}, s)[0][-1] for s in seeds])
        self.assertLess(ts_mean, dts_mean * 0.5)
        self.assertLess(ts_mean, sw_mean * 0.5)

    def test_multiseed_abrupt_nonstationary_beats_stationary_ts(self):
        env = AbruptShiftEnv(horizon=2400, n_arms=6)
        seeds = list(range(20, 28))
        ts_r = np.mean([run_trial(env, ThompsonSampling, {}, s)[0][-1] for s in seeds])
        dts_r = np.mean([run_trial(env, DiscountedTS, {"gamma": 0.995}, s)[0][-1] for s in seeds])
        sw_r = np.mean([run_trial(env, SlidingWindowUCB, {"tau": 200, "xi": 0.6}, s)[0][-1] for s in seeds])
        self.assertLess(dts_r, ts_r * 0.5)
        self.assertLess(sw_r, ts_r * 0.6)

    def test_sw_ucb_random_zero_arm_tie_break(self):
        picks = set()
        for s in range(30):
            pol = SlidingWindowUCB(4, np.random.default_rng(s), tau=4, xi=0.6)
            pol.w_counts = np.array([1.0, 0.0, 0.0, 0.0])
            picks.add(pol.select(10))
        self.assertGreater(len(picks), 1, "Zero-count arms must tie-break randomly, not always lowest index")

    def test_results_artifacts_v2(self):
        res = Path(__file__).resolve().parent.parent / "results"
        data = json.loads((res / "metrics.json").read_text())
        self.assertEqual(len(data["results"]), 18)
        self.assertGreater(data["t_critical_95"], 2.0)


if __name__ == "__main__":
    unittest.main()

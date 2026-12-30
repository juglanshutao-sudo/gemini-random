import unittest
import numpy as np
from src.benchmark import generate_env, run_d_linucb, run_exp3, run_lints, run_linucb


class TestBanditBenchmarkV2(unittest.TestCase):
    def test_contextual_methods_beat_context_free_exp3(self):
        rng = np.random.default_rng(7)
        ctx, rew, tmeans, omeans = generate_env(400, 6, 5, 0.1, None, rng)
        r_ucb = run_linucb(ctx, rew, tmeans, omeans)[-1]
        r_ts = run_lints(ctx, rew, tmeans, omeans, v=0.25, lam=1.0, rng=np.random.default_rng(8))[-1]
        r_exp3 = run_exp3(ctx, rew, tmeans, omeans, gamma=0.12, rng=np.random.default_rng(9))[-1]
        self.assertLess(r_ucb, r_exp3 * 0.4)
        self.assertLess(r_ts, r_exp3 * 0.5)

    def test_d_linucb_beats_stationary_linucb_under_drift(self):
        rng = np.random.default_rng(11)
        ctx, rew, tmeans, omeans = generate_env(600, 8, 6, 0.1, 300, rng)
        r_ucb = run_linucb(ctx, rew, tmeans, omeans)[-1]
        r_ducb = run_d_linucb(ctx, rew, tmeans, omeans, gamma=0.985)[-1]
        self.assertLess(r_ducb, r_ucb)


if __name__ == "__main__":
    unittest.main()

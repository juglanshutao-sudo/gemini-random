import unittest
import numpy as np
from src.benchmark import generate_bandit_env, run_linucb, run_lints, run_eps_greedy_ridge, run_exp3


class TestContextualBandits(unittest.TestCase):
    def test_contextual_methods_beat_context_blind_exp3(self):
        rng = np.random.default_rng(17)
        X, r, tm, opt = generate_bandit_env(400, 8, 6, "stationary_low_noise", rng)
        reg_ucb = float(np.sum(opt - run_linucb(X, r, tm)))
        reg_ts = float(np.sum(opt - run_lints(X, r, tm, seed=17)))
        reg_exp3 = float(np.sum(opt - run_exp3(X, r, tm, seed=17)))
        self.assertLess(reg_ucb, reg_exp3 * 0.5)
        self.assertLess(reg_ts, reg_exp3 * 0.5)


if __name__ == "__main__":
    unittest.main()

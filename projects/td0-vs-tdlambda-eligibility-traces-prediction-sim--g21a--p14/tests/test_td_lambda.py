import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from td_lambda import (
    random_walk_true_values, run_mc_on_episodes, run_mc_prediction, run_td_lambda, run_td_lambda_on_episodes
)


class TestTDLambda(unittest.TestCase):
    def test_convergence_and_offline_equivalence(self):
        v_true = random_walk_true_values(5)
        for lam in (0.0, 0.4, 0.8):
            v_hat = run_td_lambda(5, lam=lam, alpha=0.05, episodes=400, seed=42)
            self.assertLess(float(np.sqrt(np.mean((v_hat - v_true) ** 2))), 0.12)
        v_mc = run_mc_prediction(5, alpha=0.03, episodes=400, seed=42)
        self.assertLess(float(np.sqrt(np.mean((v_mc - v_true) ** 2))), 0.18)

        ep = [[(2, 0.0), (1, 0.0), (2, 0.0), (3, 0.0), (4, 1.0)]]
        v_td = run_td_lambda_on_episodes(ep, 5, lam=1.0, alpha=0.05, gamma=0.9, offline=True)
        v_mc_off = run_mc_on_episodes(ep, 5, alpha=0.05, gamma=0.9, offline=True)
        self.assertTrue(np.allclose(v_td, v_mc_off, atol=1e-12))

        with self.assertRaises(ValueError):
            run_td_lambda(5, lam=1.5)


if __name__ == "__main__":
    unittest.main()

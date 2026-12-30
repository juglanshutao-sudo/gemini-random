import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from td_lambda import random_walk_true_values, run_td_lambda, run_mc_prediction


class TestTDLambda(unittest.TestCase):
    def test_convergence_to_true_values(self):
        v_true = random_walk_true_values(5)
        for lam in (0.0, 0.4, 0.8):
            v_hat = run_td_lambda(5, lam=lam, alpha=0.05, episodes=400, seed=42)
            rmse = float(np.sqrt(np.mean((v_hat - v_true) ** 2)))
            self.assertLess(rmse, 0.12)
        v_mc = run_mc_prediction(5, alpha=0.03, episodes=400, seed=42)
        self.assertLess(float(np.sqrt(np.mean((v_mc - v_true) ** 2))), 0.18)


if __name__ == "__main__":
    unittest.main()

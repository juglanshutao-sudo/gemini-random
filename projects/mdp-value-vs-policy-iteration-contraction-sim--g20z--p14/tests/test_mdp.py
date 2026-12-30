import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mdp_sim import build_gridworld_mdp, value_iteration, gauss_seidel_vi, policy_iteration


class TestMDPSim(unittest.TestCase):
    def test_vi_gsvi_pi_agree_and_contraction_bound(self):
        P, R = build_gridworld_mdp(size=6, slip=0.2)
        gamma = 0.95
        vi = value_iteration(P, R, gamma=gamma)
        gs = gauss_seidel_vi(P, R, gamma=gamma)
        pi = policy_iteration(P, R, gamma=gamma)
        self.assertTrue(vi["converged"] and gs["converged"] and pi["converged"])
        self.assertLess(float(np.max(np.abs(vi["V"] - pi["V"]))), 1e-6)
        self.assertLess(float(np.max(np.abs(gs["V"] - pi["V"]))), 1e-6)
        self.assertLess(pi["iters"], gs["iters"])
        self.assertLess(gs["iters"], vi["iters"])
        # Verify Banach contraction bound r[k] <= gamma * r[k-1] + 1e-12
        res = vi["residuals"]
        for k in range(1, len(res)):
            self.assertLessEqual(res[k], gamma * res[k - 1] + 1e-12)

    def test_validation(self):
        with self.assertRaises(ValueError):
            build_gridworld_mdp(size=1)
        P, R = build_gridworld_mdp(size=3)
        with self.assertRaises(ValueError):
            value_iteration(P, R, gamma=1.0)
        P_bad = P.copy()
        P_bad[0, 0, 0] += 0.5
        with self.assertRaises(ValueError):
            policy_iteration(P_bad, R, gamma=0.9)


if __name__ == "__main__":
    unittest.main()

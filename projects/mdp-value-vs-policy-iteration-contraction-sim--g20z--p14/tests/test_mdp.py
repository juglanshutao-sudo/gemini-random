import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mdp_sim import build_gridworld_mdp, value_iteration, gauss_seidel_vi, policy_iteration


class TestMDPSim(unittest.TestCase):
    def test_vi_gsvi_pi_agree(self):
        P, R = build_gridworld_mdp(size=6, slip=0.2)
        vi = value_iteration(P, R, gamma=0.95)
        gs = gauss_seidel_vi(P, R, gamma=0.95)
        pi = policy_iteration(P, R, gamma=0.95)
        self.assertLess(float(np.max(np.abs(vi["V"] - pi["V"]))), 1e-6)
        self.assertLess(float(np.max(np.abs(gs["V"] - pi["V"]))), 1e-6)
        self.assertLess(pi["iters"], gs["iters"])
        self.assertLess(gs["iters"], vi["iters"])


if __name__ == "__main__":
    unittest.main()

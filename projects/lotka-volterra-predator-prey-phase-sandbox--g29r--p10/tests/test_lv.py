import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from lotka_volterra import invariant_H, simulate_rk4

class TestLotkaVolterra(unittest.TestCase):
    def test_hamiltonian_conservation(self):
        traj = simulate_rk4(10.0, 2.0, dt=0.01, steps=600)
        h0 = invariant_H(10.0, 2.0, 1.1, 0.4, 0.1, 0.4)
        h1 = invariant_H(traj[-1][1], traj[-1][2], 1.1, 0.4, 0.1, 0.4)
        self.assertAlmostEqual(h0, h1, places=5)

if __name__ == "__main__":
    unittest.main()

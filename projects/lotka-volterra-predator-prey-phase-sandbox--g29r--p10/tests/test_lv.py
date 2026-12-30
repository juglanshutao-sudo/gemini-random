import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from lotka_volterra import simulate_rk4, invariant_H


class TestLotkaVolterra(unittest.TestCase):
    def test_hamiltonian_conservation_and_validation(self):
        traj = simulate_rk4(10.0, 2.0, dt=0.01, steps=400)
        h0 = traj[0][3]
        self.assertLess(max(abs(pt[3] - h0) for pt in traj), 1e-5)
        with self.assertRaises(ValueError):
            invariant_H(10.0, 2.0, alpha=float("nan"))
        with self.assertRaises(ValueError):
            simulate_rk4(True, 2.0)
        with self.assertRaises(ValueError):
            simulate_rk4(10.0, 2.0, steps=0)


if __name__ == "__main__":
    unittest.main()

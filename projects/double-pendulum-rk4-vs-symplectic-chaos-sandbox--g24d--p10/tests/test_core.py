import math, unittest
from src.core import hamiltonian_energy, simulate_energy_drift, step_rk4, step_symplectic_midpoint


class TestDoublePendulum(unittest.TestCase):
    def test_energy_conservation_small_dt(self):
        s0 = (math.pi * 0.65, math.pi * 0.45, 0.0, 0.0)
        res = simulate_energy_drift(s0, dt=0.005, steps=800)
        self.assertLess(res["rk4_max_drift"], 1e-3)
        self.assertLess(res["symplectic_max_drift"], 2e-2)

    def test_chaotic_divergence_on_tiny_perturbation(self):
        sA = (2.1, 2.0, 0.0, 0.0)
        sB = (2.1 + 1e-5, 2.0, 0.0, 0.0)
        for _ in range(1200):
            sA = step_rk4(sA, 0.01)
            sB = step_rk4(sB, 0.01)
        dist = math.hypot(sA[0] - sB[0], sA[1] - sB[1])
        self.assertGreater(dist, 0.1)


if __name__ == "__main__":
    unittest.main()

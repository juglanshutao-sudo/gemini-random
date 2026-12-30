import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from gas_sim import ElasticGas2D

class TestGasSim(unittest.TestCase):
    def test_energy_conservation(self):
        sim = ElasticGas2D(n=25, width=10.0, height=10.0, radius=0.2, speed=2.0, seed=7)
        e0 = sim.kinetic_energy()
        for _ in range(120):
            sim.step(0.01)
        self.assertAlmostEqual(sim.kinetic_energy(), e0, places=6)

if __name__ == "__main__":
    unittest.main()

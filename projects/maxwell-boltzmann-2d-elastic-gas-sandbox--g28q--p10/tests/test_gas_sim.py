import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from gas_sim import ElasticGas2D

class TestElasticGas2D(unittest.TestCase):
    def test_energy_conservation_and_bounds(self):
        sim = ElasticGas2D(n=36, width=10.0, height=10.0, radius=0.2, speed=2.5, seed=7)
        ke0 = sim.kinetic_energy()
        for _ in range(80):
            sim.step(0.01)
        self.assertAlmostEqual(sim.kinetic_energy(), ke0, places=6)
        for p in sim.particles:
            self.assertGreaterEqual(p[0], sim.radius - 1e-9)
            self.assertLessEqual(p[0], sim.width - sim.radius + 1e-9)
            self.assertGreaterEqual(p[1], sim.radius - 1e-9)
            self.assertLessEqual(p[1], sim.height - sim.radius + 1e-9)

    def test_validation_and_coincident_separation(self):
        with self.assertRaises(ValueError):
            ElasticGas2D(n=4, width=1.0, height=1.0, radius=0.6)
        with self.assertRaises(ValueError):
            ElasticGas2D(n=4, speed=float("nan"))
        sim = ElasticGas2D(n=2, width=5.0, height=5.0, radius=0.25, speed=1.0)
        sim.particles[0] = [2.5, 2.5, 1.0, 0.0]
        sim.particles[1] = [2.5, 2.5, -1.0, 0.0]
        sim.step(0.01)
        dist = math.hypot(sim.particles[1][0] - sim.particles[0][0], sim.particles[1][1] - sim.particles[0][1])
        self.assertGreaterEqual(dist, 2 * sim.radius - 1e-6)
        with self.assertRaises(ValueError):
            sim.speed_histogram(bins=0)

if __name__ == "__main__":
    unittest.main()

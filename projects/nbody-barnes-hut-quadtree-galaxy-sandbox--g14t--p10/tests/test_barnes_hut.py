import math
import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from barnes_hut import Body, accelerations_barnes_hut, accelerations_direct, leapfrog_step, total_energy, total_momentum


class TestBarnesHut(unittest.TestCase):
    def test_theta_zero_matches_direct_exact(self):
        rng = random.Random(42)
        bodies = [Body(rng.uniform(-10, 10), rng.uniform(-10, 10), 0.0, 0.0, rng.uniform(0.5, 3.0)) for _ in range(30)]
        a_dir = accelerations_direct(bodies, G=1.0, softening=0.2)
        a_bh0 = accelerations_barnes_hut(bodies, theta=0.0, G=1.0, softening=0.2)
        for (ax1, ay1), (ax2, ay2) in zip(a_dir, a_bh0):
            self.assertAlmostEqual(ax1, ax2, places=9)
            self.assertAlmostEqual(ay1, ay2, places=9)

    def test_near_coincident_and_edge_cases(self):
        self.assertEqual(accelerations_barnes_hut([]), [])
        self.assertEqual(accelerations_barnes_hut([Body(0, 0, 0, 0, 1.0)]), [(0.0, 0.0)])
        # Near-coincident bodies separated by < 1e-12
        bs = [Body(0.0, 0.0, 0.0, 0.0, 1.0), Body(1e-13, 0.0, 0.0, 0.0, 2.0), Body(10.0, 0.0, 0.0, 0.0, 1.0)]
        a_dir = accelerations_direct(bs, G=1.0, softening=0.1)
        a_bh = accelerations_barnes_hut(bs, theta=0.0, G=1.0, softening=0.1)
        for (ax1, ay1), (ax2, ay2) in zip(a_dir, a_bh):
            self.assertAlmostEqual(ax1, ax2, places=8)
            self.assertAlmostEqual(ay1, ay2, places=8)

    def test_energy_and_momentum_conservation(self):
        bodies = [Body(-1.0, 0.0, 0.0, -0.5, 1.5), Body(1.0, 0.0, 0.0, 0.5, 1.0)]
        e0 = total_energy(bodies, G=1.0, softening=0.1)
        p0 = total_momentum(bodies)
        for _ in range(100):
            leapfrog_step(bodies, dt=0.01, theta=0.0, G=1.0, softening=0.1)
        e1 = total_energy(bodies, G=1.0, softening=0.1)
        p1 = total_momentum(bodies)
        self.assertLess(abs(e1 - e0), 1e-3)
        self.assertAlmostEqual(p0[0], p1[0], places=9)
        self.assertAlmostEqual(p0[1], p1[1], places=9)


if __name__ == "__main__":
    unittest.main()

import math
import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from barnes_hut import Body, accelerations_barnes_hut, accelerations_direct, leapfrog_step, total_energy


class TestBarnesHut(unittest.TestCase):
    def test_theta_zero_matches_direct_exact(self):
        rng = random.Random(42)
        bodies = [Body(rng.uniform(-10, 10), rng.uniform(-10, 10), 0.0, 0.0, rng.uniform(0.5, 3.0)) for _ in range(30)]
        a_dir = accelerations_direct(bodies, G=1.0, softening=0.2)
        a_bh0 = accelerations_barnes_hut(bodies, theta=0.0, G=1.0, softening=0.2)
        for (ax1, ay1), (ax2, ay2) in zip(a_dir, a_bh0):
            self.assertAlmostEqual(ax1, ax2, places=9)
            self.assertAlmostEqual(ay1, ay2, places=9)

    def test_theta_half_approximation_accuracy(self):
        rng = random.Random(7)
        bodies = [Body(rng.uniform(-10, 10), rng.uniform(-10, 10), 0.0, 0.0, 1.0) for _ in range(40)]
        a_dir = accelerations_direct(bodies, G=1.0, softening=0.3)
        a_bh = accelerations_barnes_hut(bodies, theta=0.5, G=1.0, softening=0.3)
        rel_errs = []
        for (ax1, ay1), (ax2, ay2) in zip(a_dir, a_bh):
            mag = math.hypot(ax1, ay1)
            if mag > 1e-6:
                rel_errs.append(math.hypot(ax1 - ax2, ay1 - ay2) / mag)
        self.assertLess(sum(rel_errs) / len(rel_errs), 0.05)

    def test_leapfrog_energy_stability(self):
        bodies = [Body(-1.0, 0.0, 0.0, -0.5, 1.0), Body(1.0, 0.0, 0.0, 0.5, 1.0)]
        e0 = total_energy(bodies, G=1.0, softening=0.1)
        for _ in range(100):
            leapfrog_step(bodies, dt=0.01, theta=0.0, G=1.0, softening=0.1)
        e1 = total_energy(bodies, G=1.0, softening=0.1)
        self.assertLess(abs(e1 - e0), 1e-3)


if __name__ == "__main__":
    unittest.main()

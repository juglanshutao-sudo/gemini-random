import unittest
import numpy as np
from src.boids import BoidFlock


class TestBoids(unittest.TestCase):
    def test_speed_bound_and_alignment(self):
        flock = BoidFlock(n=40, max_speed=4.0, seed=0)
        for _ in range(15):
            flock.step()
        spds = np.linalg.norm(flock.vel, axis=1)
        self.assertLessEqual(float(spds.max()), 4.0001)
        self.assertGreaterEqual(flock.polarization(), 0.0)


if __name__ == "__main__":
    unittest.main()

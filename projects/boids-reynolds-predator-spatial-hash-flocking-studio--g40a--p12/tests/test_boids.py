import unittest
import numpy as np
from src.boids import BoidFlock


class TestBoids(unittest.TestCase):
    def test_flock_steps_and_bounds(self):
        flock = BoidFlock(n=40, width=200.0, height=200.0, max_speed=4.0, seed=1)
        for _ in range(10):
            flock.step(predator=[100.0, 100.0])
        self.assertTrue(np.all(flock.pos >= 0.0) and np.all(flock.pos < 200.0))
        speeds = np.linalg.norm(flock.vel, axis=1)
        self.assertTrue(np.all(speeds <= 4.0 + 1e-9))

    def test_toroidal_wrap_neighbor_interaction(self):
        flock = BoidFlock(n=2, width=100.0, height=100.0, max_speed=4.0, seed=0)
        flock.pos = np.array([[1.0, 50.0], [99.0, 50.0]])
        flock.vel = np.zeros((2, 2))
        flock.step(radius=10.0, sep_radius=5.0, w_sep=1.0, w_ali=0.0, w_coh=0.0)
        self.assertGreater(flock.vel[0, 0], 0.0)
        self.assertLess(flock.vel[1, 0], 0.0)

    def test_invalid_params(self):
        with self.assertRaises(ValueError):
            BoidFlock(max_speed=float("nan"))
        with self.assertRaises(ValueError):
            BoidFlock(width=True)
        flock = BoidFlock(n=5)
        with self.assertRaises(ValueError):
            flock.step(w_sep=float("nan"))
        with self.assertRaises(ValueError):
            flock.step(radius=True)


if __name__ == "__main__":
    unittest.main()

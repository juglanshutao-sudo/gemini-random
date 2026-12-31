import unittest
import numpy as np
from src.nonlinear_filters import (
    simulate_trajectory, run_ekf, run_ukf, run_particle_filter, run_enkf,
    position_rmse, velocity_rmse,
)


class TestNonlinearFilters(unittest.TestCase):
    def test_all_filters_track_target(self):
        xs, zs = simulate_trajectory(steps=60, seed=7)
        x0 = xs[0] + np.array([0.4, -0.4, 0.1, -0.1])
        for fn in (run_ekf, run_ukf, lambda z, x: run_particle_filter(z, x, n_particles=200, seed=7), lambda z, x: run_enkf(z, x, n_ens=60, seed=7)):
            est = fn(zs, x0)
            self.assertEqual(est.shape, xs.shape)
            self.assertTrue(np.isfinite(est).all())
            self.assertLess(position_rmse(xs, est), 1.5)
            self.assertLess(velocity_rmse(xs, est), 1.5)

    def test_ukf_psd_near_origin(self):
        zs = np.array([[0.15, 0.0], [0.15, 2.5], [0.15, -2.5]])
        est = run_ukf(zs, np.array([0.1, 0.0, 0.0, 0.0]), r_range=1e-3, r_bearing=1e-3)
        self.assertTrue(np.isfinite(est).all())

    def test_input_validation(self):
        zs = np.array([[1.0, 0.0], [1.1, 0.1]])
        x0 = np.array([1.0, 0.0, 0.1, 0.0])
        with self.assertRaises(ValueError):
            run_particle_filter(zs, x0, r_range=0.0)
        with self.assertRaises(ValueError):
            run_particle_filter(zs, x0, r_bearing=0.0)
        with self.assertRaises(ValueError):
            run_particle_filter(zs, x0, n_particles=0)
        with self.assertRaises(ValueError):
            run_enkf(zs, x0, n_ens=1)


if __name__ == "__main__":
    unittest.main()

import unittest
import numpy as np
from src.nonlinear_filters import simulate_trajectory, run_ekf, run_ukf, run_particle_filter, run_enkf, pos_rmse


class TestNonlinearFilters(unittest.TestCase):
    def test_all_filters_track_target(self):
        xs, zs = simulate_trajectory(T=40, seed=0)
        x0 = xs[0] + np.array([0.4, -0.4, 0.1, 0.1])
        for est in (
            run_ekf(zs, x0),
            run_ukf(zs, x0),
            run_particle_filter(zs, x0, n_particles=200, seed=0),
            run_enkf(zs, x0, n_ens=60, seed=0),
        ):
            self.assertEqual(est.shape, xs.shape)
            self.assertLess(pos_rmse(xs, est), 1.5)


if __name__ == "__main__":
    unittest.main()

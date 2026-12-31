import unittest
import numpy as np
from src.filters import FILTERS, simulate_trajectory

class TestNonlinearFilters(unittest.TestCase):
    def test_all_filters_track(self):
        rng = np.random.default_rng(7)
        xs, ys, Q, R = simulate_trajectory(40, 0.08, 0.25, 0.03, rng)
        x0 = np.array([12.2, -4.8, 1.3, 0.85])
        P0 = np.diag([1.0, 1.0, 0.3, 0.3])
        for name, fn in FILTERS.items():
            est, covs = fn(ys, Q, R, x0, P0, np.random.default_rng(9))
            self.assertEqual(est.shape, xs.shape)
            rmse = float(np.sqrt(np.mean((est[:, :2] - xs[:, :2])**2)))
            self.assertLess(rmse, 2.0, f"{name} rmse={rmse}")

if __name__ == "__main__":
    unittest.main()

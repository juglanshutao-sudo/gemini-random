import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from thermal import step_ftcs, step_adi_crank_nicolson, cfl_number

class TestThermal(unittest.TestCase):
    def test_ftcs_blows_up_above_cfl_while_adi_stays_stable(self):
        u0 = np.zeros((24, 24), dtype=float)
        u0[10:14, 10:14] = 100.0
        alpha, dt, dx = 1.0, 0.4, 1.0
        self.assertGreater(cfl_number(alpha, dt, dx), 0.25)
        uf, ua = u0.copy(), u0.copy()
        for _ in range(25):
            uf = step_ftcs(uf, alpha, dt, dx)
            ua = step_adi_crank_nicolson(ua, alpha, dt, dx)
        self.assertGreater(np.max(np.abs(uf)), 1000.0)
        self.assertLessEqual(np.max(ua), 100.0 + 1e-9)

    def test_rejects_invalid_params_and_couples_interior_dirichlet(self):
        u0 = np.zeros((7, 7), dtype=float)
        with self.assertRaises(ValueError):
            cfl_number(1.0, -0.1, 1.0)
        with self.assertRaises(ValueError):
            step_adi_crank_nicolson(u0, 1.0, 0.1, dx=0.0)
        mask = np.zeros((7, 7), dtype=bool); mask[3, 3] = True
        vals = np.zeros((7, 7), dtype=float); vals[3, 3] = 100.0
        ua = step_adi_crank_nicolson(u0, 1.0, 0.2, 1.0, mask, vals)
        self.assertAlmostEqual(ua[3, 3], 100.0, places=9)
        self.assertGreater(ua[3, 2], 0.0)

if __name__ == "__main__":
    unittest.main()

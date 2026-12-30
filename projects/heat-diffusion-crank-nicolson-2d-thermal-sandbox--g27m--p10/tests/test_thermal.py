import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from thermal import step_ftcs, step_adi_crank_nicolson, cfl_number

class TestThermal(unittest.TestCase):
    def test_ftcs_blows_up_above_cfl_while_adi_stays_stable(self):
        u0 = np.zeros((24, 24), dtype=float)
        u0[10:14, 10:14] = 100.0
        alpha, dt, dx = 1.0, 0.4, 1.0  # r = 0.4 > 0.25 CFL limit
        self.assertGreater(cfl_number(alpha, dt, dx), 0.25)
        uf = u0.copy()
        ua = u0.copy()
        for _ in range(25):
            uf = step_ftcs(uf, alpha, dt, dx)
            ua = step_adi_crank_nicolson(ua, alpha, dt, dx)
        self.assertGreater(np.max(np.abs(uf)), 1000.0)
        self.assertLessEqual(np.max(ua), 100.0 + 1e-9)
        self.assertGreaterEqual(np.min(ua), -1e-6)

if __name__ == "__main__":
    unittest.main()

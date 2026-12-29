import math, unittest
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import burgers_lab as bl

class TestBurgersLab(unittest.TestCase):
    def test_cole_hopf_small_nu_no_overflow(self):
        x = np.linspace(0, 2 * math.pi, 64, endpoint=False)
        u = bl.cole_hopf_exact(x, t=1.6, nu=0.002)
        self.assertTrue(np.all(np.isfinite(u)))
        self.assertLessEqual(float(np.max(np.abs(u))), 1.0001)

    def test_tvd_superbee_beats_spectral_at_shock(self):
        x = np.linspace(0, 2 * math.pi, 64, endpoint=False)
        u_ex = bl.cole_hopf_exact(x, 1.6, 0.002)
        _, u_spec, _ = bl.solve_spectral(64, 0.002, 1.6, dealias=True)
        _, u_sup = bl.solve_fvm(64, 0.002, 1.6, scheme="superbee")
        err_spec = float(np.sqrt(np.mean((u_spec - u_ex) ** 2)))
        err_sup = float(np.sqrt(np.mean((u_sup - u_ex) ** 2)))
        self.assertLess(err_sup * 10.0, err_spec)
        self.assertLessEqual(bl.total_variation(u_sup), bl.total_variation(u_ex) * 1.05)

if __name__ == "__main__":
    unittest.main()

# V2 Regression: flat/negative-slope plateau & large n_quad Cole-Hopf stability
class TestBurgersV2Regressions(unittest.TestCase):
    def test_cole_hopf_large_nquad_no_overflow(self):
        x = np.linspace(0, 2 * math.pi, 32, endpoint=False)
        u = bl.cole_hopf_exact(x, t=1.6, nu=0.002, n_quad=600)
        self.assertTrue(np.all(np.isfinite(u)))

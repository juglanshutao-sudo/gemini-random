import os, sys, unittest
import numpy as np
from scipy.linalg import expm as scipy_expm
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from expm_solvers import expm_taylor, expm_pade_scaling, expm_eig, expm_arnoldi_action

class TestExpm(unittest.TestCase):
    def test_skew_symmetric_is_orthogonal(self):
        A = np.array([[0.0, -1.2, 0.4], [1.2, 0.0, -0.7], [-0.4, 0.7, 0.0]])
        ref = scipy_expm(A)
        for fn in (expm_taylor, expm_pade_scaling, expm_eig):
            E = fn(A)
            self.assertLess(np.linalg.norm(E - ref), 1e-10)
            self.assertLess(np.linalg.norm(E.T @ E - np.eye(3)), 1e-10)
        v = np.array([1.0, -2.0, 0.5])
        self.assertLess(np.linalg.norm(expm_arnoldi_action(A, v, m=3) - ref @ v), 1e-10)

if __name__ == "__main__":
    unittest.main()

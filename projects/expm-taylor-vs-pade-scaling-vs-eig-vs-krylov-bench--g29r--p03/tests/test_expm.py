import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from expm_solvers import expm_taylor, expm_taylor_scaling, expm_pade_scaling, expm_eig, expm_arnoldi_action


class TestExpm(unittest.TestCase):
    def test_skew_symmetric_is_orthogonal(self):
        A = np.array([[0.0, -0.7, 0.2], [0.7, 0.0, -0.5], [-0.2, 0.5, 0.0]])
        for fn in (expm_taylor, expm_taylor_scaling, expm_pade_scaling, expm_eig):
            E = fn(A)
            self.assertLess(np.linalg.norm(E.T @ E - np.eye(3)), 1e-11)
        v = np.array([1.0, 0.0, -1.0])
        self.assertLess(np.linalg.norm(expm_arnoldi_action(A, v, m=3) - expm_pade_scaling(A) @ v), 1e-12)

    def test_zero_defective_happy_breakdown_and_guards(self):
        Z = np.zeros((3, 3))
        self.assertTrue(np.allclose(expm_pade_scaling(Z), np.eye(3)))
        self.assertTrue(np.allclose(expm_taylor_scaling(Z), np.eye(3)))
        # Defective Jordan block exact exp: [[e, e, e/2], [0, e, e], [0, 0, e]]
        J = np.array([[1.0, 1.0, 0.0], [0.0, 1.0, 1.0], [0.0, 0.0, 1.0]])
        e = np.e
        exact = np.array([[e, e, 0.5 * e], [0.0, e, e], [0.0, 0.0, e]])
        self.assertLess(np.linalg.norm(expm_pade_scaling(J) - exact), 1e-12)
        self.assertLess(np.linalg.norm(expm_taylor_scaling(J) - exact), 1e-12)
        # Arnoldi happy breakdown on eigenvector & zero vector
        D = np.diag([1.0, 2.0, 3.0])
        self.assertTrue(np.allclose(expm_arnoldi_action(D, [1.0, 0.0, 0.0], m=3), [np.e, 0.0, 0.0]))
        self.assertTrue(np.allclose(expm_arnoldi_action(D, [0.0, 0.0, 0.0], m=3), [0.0, 0.0, 0.0]))
        with self.assertRaises(ValueError):
            expm_arnoldi_action(D, [1.0, 0.0, 0.0], m=0)
        with self.assertRaises(OverflowError):
            expm_eig(np.diag([1000.0, 1.0]))


if __name__ == "__main__":
    unittest.main()

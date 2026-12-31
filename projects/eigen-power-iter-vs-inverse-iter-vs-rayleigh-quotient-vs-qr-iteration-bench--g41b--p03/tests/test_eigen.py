import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from eigen_solvers import (
    make_spd_matrix,
    power_iteration,
    qr_iteration_wilkinson,
    rayleigh_quotient_iteration,
    shifted_inverse_iteration,
)


class TestEigenSolvers(unittest.TestCase):
    def test_all_solvers_small_and_medium_gaps(self):
        for gap in (0.02, 0.15):
            A, lam_true = make_spd_matrix(24, gap=gap, seed=3)
            norm_A = float(np.linalg.norm(A, "fro"))
            l1, v1, _, c1 = power_iteration(A, max_iter=1200, tol=1e-10, seed=1)
            l2, v2, _, c2 = shifted_inverse_iteration(A, shift=10.5, max_iter=300, tol=1e-10, seed=1)
            l3, v3, _, c3 = rayleigh_quotient_iteration(A, max_iter=40, tol=1e-10, seed=1, shift_hint=10.5)
            l4, _, c4 = qr_iteration_wilkinson(A, max_iter=800, tol=1e-10)
            self.assertTrue(all([c1, c2, c3, c4]))
            for lam in (l1, l2, l3, l4):
                self.assertAlmostEqual(lam, lam_true, places=8)
            for lam, v in ((l1, v1), (l2, v2), (l3, v3)):
                self.assertLess(np.linalg.norm(A @ v - lam * v) / norm_A, 1e-9)

    def test_edge_cases_zero_singular_n2(self):
        # Zero matrix should not produce NaN
        Z = np.zeros((4, 4))
        for fn in (power_iteration, rayleigh_quotient_iteration):
            lam, v, _, conv = fn(Z)
            self.assertEqual(lam, 0.0)
            self.assertTrue(np.all(np.isfinite(v)))
            self.assertTrue(conv)
        # Exact singular shift returns valid eigenvector
        D = np.diag([10.0, 5.0, 1.0])
        lam, v, _, conv = shifted_inverse_iteration(D, shift=10.0, tol=1e-10, seed=0)
        self.assertAlmostEqual(lam, 10.0, places=9)
        self.assertLess(np.linalg.norm(D @ v - lam * v), 1e-9)
        # n=2 respects gap
        A2, _ = make_spd_matrix(2, gap=0.15, seed=0)
        eigs = np.sort(np.linalg.eigvalsh(A2))
        self.assertAlmostEqual(eigs[0], 8.5, places=6)
        self.assertAlmostEqual(eigs[1], 10.0, places=6)


if __name__ == "__main__":
    unittest.main()

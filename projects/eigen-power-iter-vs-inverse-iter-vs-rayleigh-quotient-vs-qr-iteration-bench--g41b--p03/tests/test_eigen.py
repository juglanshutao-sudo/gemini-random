import unittest
from src.eigen_solvers import make_spd_matrix, power_iteration, shifted_inverse_iteration, rayleigh_quotient_iteration, qr_iteration_wilkinson


class TestEigenSolvers(unittest.TestCase):
    def test_dominant_eigenvalue_agreement(self):
        A, lam_true = make_spd_matrix(20, gap=0.2, seed=2)
        l_p, _, _ = power_iteration(A, max_iter=400, tol=1e-9, seed=2)
        l_i, _, _ = shifted_inverse_iteration(A, shift=10.3, max_iter=100, tol=1e-9, seed=2)
        l_r, _, _ = rayleigh_quotient_iteration(A, max_iter=60, tol=1e-9, seed=2)
        l_q, _ = qr_iteration_wilkinson(A, max_iter=150, tol=1e-8)
        for lam in (l_p, l_i, l_r, l_q):
            self.assertAlmostEqual(lam, lam_true, places=5)


if __name__ == "__main__":
    unittest.main()

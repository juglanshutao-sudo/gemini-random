import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from eigensolvers import power_iteration, inverse_shift_iteration, rayleigh_quotient_iteration, qr_wilkinson_symmetric
from benchmark import random_symmetric_with_spectrum, wilkinson_matrix


class TestEigenSolvers(unittest.TestCase):
    def test_wilkinson_qr_full_spectrum_accuracy(self):
        W = wilkinson_matrix(21)
        got, iters = qr_wilkinson_symmetric(W, tol=1e-11)
        ref = np.linalg.eigvalsh(W)
        self.assertTrue(np.allclose(got, ref, atol=1e-9))
        self.assertLess(iters, 300)

    def test_rqi_cubic_convergence_beats_power_on_tight_gap(self):
        rng = np.random.default_rng(12)
        A = random_symmetric_with_spectrum(np.concatenate([[10.0, 9.8], np.linspace(-3.0, 5.0, 28)]), rng)
        v0 = rng.standard_normal(30)
        _, _, it_p, _ = power_iteration(A, v0, tol=1e-10, max_iter=500)
        _, _, it_r, _ = rayleigh_quotient_iteration(A, v0, sigma0=10.15, tol=1e-10, max_iter=100)
        self.assertLess(it_r, 15)
        self.assertGreater(it_p, 100)


if __name__ == "__main__":
    unittest.main()

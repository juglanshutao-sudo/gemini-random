import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eigensolvers import (
    arnoldi_topk,
    lanczos_topk,
    make_nonsymmetric_regime,
    make_symmetric_regime,
    power_iteration_topk,
    qr_wilkinson_eigenvalues,
)


class TestEigensolversV2(unittest.TestCase):
    def test_all_solvers_recover_top5_well_separated(self):
        A, true_eigs = make_symmetric_regime(50, "well_separated", seed=42)
        v_p, _, _ = power_iteration_topk(A, k=5, max_iter=600, seed=1)
        v_q, info_q = qr_wilkinson_eigenvalues(A)
        v_lr, _, info_lr = lanczos_topk(A, k=5, m_steps=30, reorth=True, seed=1)
        v_ar, _ = arnoldi_topk(A, k=5, m_steps=30, seed=1)
        self.assertEqual(info_q["converged"], 1.0)
        self.assertLess(float(np.max(np.abs(v_p - true_eigs[:5]))), 1e-6)
        self.assertLess(float(np.max(np.abs(v_q[:5] - true_eigs[:5]))), 1e-9)
        self.assertLess(float(np.max(np.abs(v_lr - true_eigs[:5]))), 1e-9)
        self.assertLess(float(np.max(np.abs(np.real(v_ar) - true_eigs[:5]))), 1e-9)
        self.assertLess(info_lr["orth_loss"], 1e-12)

    def test_wilkinson_qr_overflow_safe_and_negative_power(self):
        # Extreme scaling 1e160 should not overflow to NaN
        A_big = np.diag([3.0e160, 2.0e160, 1.0e160])
        vals, _ = qr_wilkinson_eigenvalues(A_big)
        self.assertTrue(np.all(np.isfinite(vals)))
        self.assertTrue(np.allclose(vals, [3.0e160, 2.0e160, 1.0e160], rtol=1e-10))
        # Negative eigenvalue sign-aligned convergence
        A_neg = np.diag([-10.0, 2.0, 1.0])
        vp, _, info = power_iteration_topk(A_neg, k=1, max_iter=100, tol=1e-10, seed=0)
        self.assertAlmostEqual(float(vp[0]), -10.0, places=8)
        self.assertLess(info["matvecs"], 60)

    def test_nonsymmetric_arnoldi_and_validation(self):
        A_ns, true_ns = make_nonsymmetric_regime(40, seed=3)
        v_ns, _ = arnoldi_topk(A_ns, k=5, m_steps=30, seed=3)
        self.assertLess(float(np.max(np.abs(v_ns - true_ns[:5]))), 1e-6)
        with self.assertRaises(ValueError):
            qr_wilkinson_eigenvalues(np.array([[1.0, 5.0], [0.0, 2.0]]))
        with self.assertRaises(ValueError):
            power_iteration_topk(np.eye(3), k=0)

    def test_lanczos_breakdown_restart_recovers_full_spectrum(self):
        A = np.diag([5.0, 4.0, 3.0, 2.0, 1.0])
        vals, _, info = lanczos_topk(A, k=5, m_steps=5, reorth=True, seed=0)
        self.assertEqual(len(vals), 5)
        self.assertTrue(np.allclose(vals, [5.0, 4.0, 3.0, 2.0, 1.0], atol=1e-8))


if __name__ == "__main__":
    unittest.main()

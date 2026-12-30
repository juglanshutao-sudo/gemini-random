import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from eigensolvers import power_iteration_topk, qr_wilkinson_eigenvalues, lanczos_topk, generate_symmetric_spectrum


class TestEigensolvers(unittest.TestCase):
    def test_all_solvers_recover_top5_well_separated(self):
        A, true_eigs = generate_symmetric_spectrum("well_separated", n=50, seed=12)
        v_pw, _ = power_iteration_topk(A, k=5, max_iter=600, seed=12)
        v_qr = qr_wilkinson_eigenvalues(A)[:5]
        v_lr, _, st = lanczos_topk(A, m_steps=30, k=5, reorthogonalize=True, seed=12)
        self.assertTrue(np.allclose(v_pw, true_eigs[:5], rtol=1e-4))
        self.assertTrue(np.allclose(v_qr, true_eigs[:5], rtol=1e-8))
        self.assertTrue(np.allclose(v_lr, true_eigs[:5], rtol=1e-8))
        self.assertLess(st["orth_loss"], 1e-12)

    def test_reorthogonalization_prevents_lanczos_orthogonality_collapse(self):
        A, _ = generate_symmetric_spectrum("geometric_stiff", n=80, seed=7)
        _, _, st_plain = lanczos_topk(A, m_steps=45, k=5, reorthogonalize=False, seed=7)
        _, _, st_reorth = lanczos_topk(A, m_steps=45, k=5, reorthogonalize=True, seed=7)
        self.assertGreater(st_plain["orth_loss"], 1e-2)
        self.assertLess(st_reorth["orth_loss"], 1e-12)


if __name__ == "__main__":
    unittest.main()

import unittest, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import quant_dequant_group, awq_quant, gptq_quant, gptq_cholesky_inv, eval_quant, _make_ar1_chol

class TestPTQ(unittest.TestCase):
    def test_cholesky_inv_identity(self):
        rng = np.random.default_rng(1)
        A = rng.normal(size=(32, 16))
        H = A.T @ A + 0.1 * np.eye(16)
        R = gptq_cholesky_inv(H)
        self.assertLess(np.linalg.norm(R.T @ R - np.linalg.inv(H)), 1e-10)

    def test_awq_and_gptq_beat_rtn_on_correlated_outliers(self):
        rng = np.random.default_rng(7)
        d_in, d_out = 128, 64
        L = _make_ar1_chol(d_in, rho=0.85)
        W = rng.normal(0.0, 1.0 / np.sqrt(d_in), size=(d_out, d_in))
        X_cal = rng.normal(0.0, 1.0, size=(512, d_in)) @ L.T
        X_test = rng.normal(0.0, 1.0, size=(512, d_in)) @ L.T
        X_cal[:, :3] *= 16.0
        X_test[:, :3] *= 16.0
        m_rtn, _ = eval_quant(W, quant_dequant_group(W, 3, 64), X_test)
        m_awq, _ = eval_quant(W, awq_quant(W, X_cal, 3, 64), X_test)
        m_gptq, _ = eval_quant(W, gptq_quant(W, X_cal, 3, 64), X_test)
        self.assertLess(m_awq, m_rtn * 0.6)
        self.assertLess(m_gptq, m_rtn * 0.6)

if __name__ == "__main__":
    unittest.main()

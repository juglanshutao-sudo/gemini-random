import unittest
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import quant_dequant_group, awq_quant, gptq_quant, eval_quant

class TestPTQ(unittest.TestCase):
    def test_awq_and_gptq_beat_rtn_on_outliers(self):
        rng = np.random.default_rng(7)
        W = rng.normal(0.0, 1.0 / np.sqrt(128), size=(64, 128))
        X_cal = rng.normal(0.0, 1.0, size=(512, 128))
        X_test = rng.normal(0.0, 1.0, size=(512, 128))
        X_cal[:, :3] *= 18.0
        X_test[:, :3] *= 18.0
        m_rtn, _ = eval_quant(W, quant_dequant_group(W, 3, 64), X_test)
        m_awq, _ = eval_quant(W, awq_quant(W, X_cal, 3, 64), X_test)
        m_gptq, _ = eval_quant(W, gptq_quant(W, X_cal, 3, 64), X_test)
        self.assertLess(m_awq, m_rtn * 0.85)
        self.assertLess(m_gptq, m_rtn * 0.85)

if __name__ == "__main__":
    unittest.main()

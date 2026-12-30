import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from seq_mixing import (
    generate_selective_copy_embeddings,
    eval_softmax_attention,
    eval_linear_attention,
    eval_fixed_ssm,
    eval_selective_ssm,
)


class TestSeqMixingV2(unittest.TestCase):
    def test_zero_oracle_selective_ssm_beats_fixed_and_linear(self):
        Xk, Xv, Qs, Ve, tg, wg = generate_selective_copy_embeddings(25, 128, 6, 12, 32, seed=3)
        acc_sel = eval_selective_ssm(Xk, Xv, Qs, Ve, tg, wg)
        acc_fix = eval_fixed_ssm(Xk, Xv, Qs, Ve, tg)
        acc_lin = eval_linear_attention(Xk, Xv, Qs, Ve, tg)
        acc_soft = eval_softmax_attention(Xk, Xv, Qs, Ve, tg)
        self.assertGreater(acc_sel, 0.85)
        self.assertGreater(acc_soft, 0.90)
        self.assertGreater(acc_sel, acc_fix + 0.3)
        self.assertGreater(acc_sel, acc_lin + 0.3)

    def test_input_and_parameter_guards(self):
        Xk, Xv, Qs, Ve, tg, wg = generate_selective_copy_embeddings(4, 16, 4, 8, 16, seed=0)
        with self.assertRaises(ValueError):
            eval_softmax_attention(Xk, Xv, Qs, Ve, tg, temp=0.0)
        with self.assertRaises(ValueError):
            eval_fixed_ssm(Xk, Xv, Qs, Ve, tg, decay=1.5)
        with self.assertRaises(ValueError):
            eval_softmax_attention(Xk[:, :8, :], Xv, Qs, Ve, tg)
        with self.assertRaises(ValueError):
            generate_selective_copy_embeddings(4, 8, 12, 8, 16)


if __name__ == "__main__":
    unittest.main()

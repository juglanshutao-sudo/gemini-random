import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from seq_mixing import (
    generate_selective_copy_batch,
    build_embeddings,
    eval_softmax_attention,
    eval_linear_attention,
    eval_fixed_ssm,
    eval_selective_ssm,
)


class TestSeqMixing(unittest.TestCase):
    def test_selective_ssm_beats_fixed_ssm_on_long_distractors(self):
        sym, sig, sids, tgt = generate_selective_copy_batch(20, 128, 6, 10, seed=3)
        V, Ks, Kn = build_embeddings(sym, sig, sids, 10, 6, 32, seed=3)
        acc_sel = eval_selective_ssm(sym, sig, sids, tgt, V, Ks, Kn)
        acc_fix = eval_fixed_ssm(sym, sig, sids, tgt, V, Ks, Kn)
        acc_soft = eval_softmax_attention(sym, sig, sids, tgt, V, Ks, Kn)
        self.assertGreater(acc_sel, 0.85)
        self.assertGreater(acc_soft, 0.90)
        self.assertGreater(acc_sel, acc_fix)

    def test_invalid_slots_raises(self):
        with self.assertRaises(ValueError):
            generate_selective_copy_batch(4, 8, 12, 8, seed=0)


if __name__ == "__main__":
    unittest.main()

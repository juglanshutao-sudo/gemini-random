import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import tokenizer_lab as tl

class TestTokenizerLab(unittest.TestCase):
    def test_lossless_roundtrip_all_domains(self):
        corpora, _ = tl.build_corpora()
        for domain, lines in corpora.items():
            sample = "\n".join(lines[:4])
            bpe = tl.PureBPE()
            bpe.train(lines[:10], target_vocab_size=96)
            self.assertEqual(bpe.decode(bpe.encode(sample)), sample, f"BPE roundtrip failed on {domain}")
            uni = tl.PureUnigramLM(max_piece_len=6)
            uni.train(lines[:10], target_vocab_size=96)
            self.assertEqual(uni.decode(uni.encode(sample)), sample, f"Unigram roundtrip failed on {domain}")

    def test_boundary_f1_range(self):
        self.assertAlmostEqual(tl.boundary_f1(["un", "happi", "ness"], ["un", "happi", "ness"]), 1.0)
        self.assertAlmostEqual(tl.boundary_f1(["unhappiness"], ["un", "happi", "ness"]), 0.0)

if __name__ == "__main__":
    unittest.main()

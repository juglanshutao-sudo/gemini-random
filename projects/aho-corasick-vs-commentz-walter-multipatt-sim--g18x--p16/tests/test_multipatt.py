import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from multipatt import AhoCorasick, SetWiseHorspool


class TestMultiPatt(unittest.TestCase):
    def test_exact_equivalence_overlapping_patterns(self):
        pats = ["he", "she", "his", "hers", "sh", "ers"]
        text = "ushers and his hers she"
        ac = sorted(AhoCorasick(pats).search(text))
        sw = sorted(SetWiseHorspool(pats).search(text))
        self.assertEqual(ac, sw)
        self.assertIn((1, 4, "she"), ac)
        self.assertIn((2, 6, "hers"), ac)


if __name__ == "__main__":
    unittest.main()

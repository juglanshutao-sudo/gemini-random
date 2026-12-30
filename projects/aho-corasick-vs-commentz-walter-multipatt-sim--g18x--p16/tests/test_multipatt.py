import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from multipatt import AhoCorasick, SetWiseHorspool


class TestMultiPattV2(unittest.TestCase):
    def test_dedup_and_equivalence(self):
        pats = ["he", "she", "she", "his", "hers", ""]
        text = "ushers and his hers she"
        ac = sorted(AhoCorasick(pats).search(text))
        sw = sorted(SetWiseHorspool(pats).search(text))
        self.assertEqual(ac, sw)
        self.assertEqual(sum(1 for _, _, p in ac if p == "she"), 2)


if __name__ == "__main__":
    unittest.main()

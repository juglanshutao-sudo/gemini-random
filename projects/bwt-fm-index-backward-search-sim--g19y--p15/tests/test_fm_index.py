import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fm_index import FMIndex


class TestFMIndex(unittest.TestCase):
    def test_backward_search_and_exact_parity(self):
        text = "bananabananabandana$"
        fm = FMIndex(text)
        for pat in ["ana", "ban", "band", "zzz", "a"]:
            expected = [i for i in range(len(text)) if text.startswith(pat, i)]
            self.assertEqual(fm.search(pat), expected)
        self.assertEqual(fm.search(""), [])


if __name__ == "__main__":
    unittest.main()

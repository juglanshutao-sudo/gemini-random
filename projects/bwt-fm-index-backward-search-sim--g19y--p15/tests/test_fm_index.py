import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fm_index import FMIndex


class TestFMIndexV2(unittest.TestCase):
    def test_search_invert_and_sentinel_guard(self):
        text = "bananabananabandana$"
        fm = FMIndex(text)
        self.assertEqual(fm.invert_bwt(), text)
        self.assertEqual(fm.search("\x00"), [])
        for pat in ["ana", "ban", "band", "zzz", "a", text]:
            expected = [i for i in range(len(text)) if text.startswith(pat, i)]
            self.assertEqual(fm.search(pat), expected)
        self.assertEqual(FMIndex("").invert_bwt(), "")
        self.assertEqual(FMIndex("aaaa").invert_bwt(), "aaaa")
        with self.assertRaises(ValueError):
            FMIndex("bad\x00input")


if __name__ == "__main__":
    unittest.main()

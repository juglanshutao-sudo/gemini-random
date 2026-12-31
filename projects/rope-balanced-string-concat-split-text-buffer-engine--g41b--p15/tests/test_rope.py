import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rope import Rope


class TestRope(unittest.TestCase):
    def test_concat_split_insert_delete(self):
        r = Rope("Hello, ").concat(Rope("Balanced Rope World!"))
        self.assertEqual(str(r), "Hello, Balanced Rope World!")
        self.assertEqual(r.char_at(7), "B")
        self.assertEqual(r.char_at(-1), "!")
        ins = r.insert(7, "Super ")
        self.assertEqual(str(ins), "Hello, Super Balanced Rope World!")
        dl = ins.delete(7, 13)
        self.assertEqual(str(dl), "Hello, Balanced Rope World!")

    def test_repeated_concat_stays_balanced_and_unicode(self):
        r = Rope("")
        for i in range(2000):
            r = r.concat(Rope("a"))
        self.assertEqual(len(r), 2000)
        self.assertEqual(str(r), "a" * 2000)
        self.assertLess(r.height, 25)
        u = Rope("こんにちは🌍🚀日本語")
        l, rg = u.split(6)
        self.assertEqual(str(l), "こんにちは🌍")
        self.assertEqual(str(rg), "🚀日本語")
        with self.assertRaises(IndexError):
            Rope("").char_at(0)


if __name__ == "__main__":
    unittest.main()

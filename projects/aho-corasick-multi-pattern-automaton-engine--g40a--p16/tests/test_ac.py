import unittest
from src.aho_corasick import AhoCorasick


class TestAhoCorasick(unittest.TestCase):
    def test_overlapping_and_non_overlapping(self):
        ac = AhoCorasick(["he", "she", "his", "hers"])
        matches = ac.find_all("ushers")
        pats = [m[2] for m in matches]
        self.assertEqual(pats, ["she", "he", "hers"])
        non_ov = ac.find_non_overlapping("ushers")
        self.assertEqual([m[2] for m in non_ov], ["she"])

    def test_reject_bare_string(self):
        with self.assertRaises(TypeError):
            AhoCorasick("abc")
        with self.assertRaises(TypeError):
            AhoCorasick(b"abc")
        ac = AhoCorasick([])
        self.assertEqual(ac.find_all("anything"), [])


if __name__ == "__main__":
    unittest.main()

import unittest
from src.aho_corasick import AhoCorasick


class TestAhoCorasick(unittest.TestCase):
    def test_classic_ushers_and_non_overlapping(self):
        ac = AhoCorasick(["he", "she", "his", "hers"])
        hits = ac.find_all("ushers")
        found = {(s, e, p) for s, e, p in hits}
        self.assertEqual(found, {(1, 4, "she"), (2, 4, "he"), (2, 6, "hers")})
        non_ov = ac.find_non_overlapping("ushers")
        self.assertEqual(non_ov, [(1, 4, "she")])


if __name__ == "__main__":
    unittest.main()

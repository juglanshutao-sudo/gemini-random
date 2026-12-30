import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from string_index_sim import AhoCorasick, RadixTree, StandardTrie


class TestStringIndex(unittest.TestCase):
    def test_trie_vs_radix_parity_and_compression(self):
        words = ["romane", "romanus", "romulus", "rubens", "ruber", "rubicon", "rubicundus", "interstellar", "internet", "internal"]
        trie = StandardTrie()
        radix = RadixTree()
        for w in words:
            trie.insert(w)
            radix.insert(w)
        for w in words:
            self.assertTrue(trie.contains(w))
            self.assertTrue(radix.contains(w))
        for miss in ["roman", "rub", "inter", "xyz"]:
            self.assertFalse(trie.contains(miss))
            self.assertFalse(radix.contains(miss))
        self.assertLess(radix.node_count, trie.node_count)

    def test_aho_corasick_overlapping_matches(self):
        pats = ["he", "she", "his", "hers"]
        ac = AhoCorasick(pats)
        matches = sorted(ac.search("ushers"))
        self.assertEqual(matches, [(1, "she"), (2, "he"), (2, "hers")])


if __name__ == "__main__":
    unittest.main()

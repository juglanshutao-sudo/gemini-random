import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from string_index_sim import StandardTrie, RadixTree, AhoCorasick


class TestStringIndex(unittest.TestCase):
    def test_radix_compression_prefix_insert_and_delete_merge(self):
        words = ["apple", "app", "application", "romane", "romanus", "romulus", "rubens"]
        t = StandardTrie()
        r = RadixTree()
        for w in words:
            t.insert(w)
            r.insert(w)
        self.assertLess(r.node_count, t.node_count)
        for w in words:
            self.assertTrue(r.contains(w))
        before_nodes = r.node_count
        self.assertTrue(r.delete("application"))
        self.assertFalse(r.contains("application"))
        self.assertTrue(r.contains("apple"))
        self.assertTrue(r.contains("app"))
        self.assertLess(r.node_count, before_nodes)

    def test_aho_corasick_dedup_and_bruteforce_parity(self):
        pats = ["he", "he", "she", "his", "hers", "sh"]
        text = "ushers and his hershe"
        ac = AhoCorasick(pats)
        hits = sorted(ac.search(text))
        expected = []
        for p in set(pats):
            start = 0
            while True:
                idx = text.find(p, start)
                if idx == -1:
                    break
                expected.append((idx, p))
                start = idx + 1
        self.assertEqual(hits, sorted(expected))


if __name__ == "__main__":
    unittest.main()

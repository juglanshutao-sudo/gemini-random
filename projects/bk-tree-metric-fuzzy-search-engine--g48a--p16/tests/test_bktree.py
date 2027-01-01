import os, random, string, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from bktree import BKTree, levenshtein, damerau_levenshtein


class TestBKTree(unittest.TestCase):
    def test_exhaustive_parity_against_linear_scan(self):
        rng = random.Random(2027)
        words = list({"".join(rng.choices("abcdef", k=rng.randint(5, 8))) for _ in range(300)})
        tree = BKTree(levenshtein)
        for w in words:
            tree.insert(w)
        self.assertEqual(tree.size, len(words))
        total_visited = 0
        for q in words[:15]:
            hits, vis = tree.query(q, 1)
            total_visited += vis
            expected = sorted((levenshtein(q, w), w) for w in words if levenshtein(q, w) <= 1)
            self.assertEqual(hits, expected)
        # Pruning should visit strictly fewer nodes than full linear scan
        self.assertLess(total_visited, 15 * len(words))

    def test_damerau_transposition(self):
        tree = BKTree(damerau_levenshtein)
        for w in ("algorithm", "altruistic", "logarithm"):
            tree.insert(w)
        hits, _ = tree.query("algoritmh", 1)
        self.assertEqual(hits, [(1, "algorithm")])


if __name__ == "__main__":
    unittest.main()

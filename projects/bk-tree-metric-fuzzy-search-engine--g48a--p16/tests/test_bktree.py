import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from bktree import BKTree, levenshtein, damerau_levenshtein


class TestBKTree(unittest.TestCase):
    def test_exhaustive_parity_against_linear_scan(self):
        rng = random.Random(2027)
        words = list({"".join(rng.choices("abcdef", k=rng.randint(5, 8))) for _ in range(300)})
        tree = BKTree(levenshtein)
        for w in words:
            tree.insert(w)
        total_visited = 0
        for q in words[:15]:
            hits, vis = tree.query(q, 1)
            total_visited += vis
            expected = sorted((levenshtein(q, w), w) for w in words if levenshtein(q, w) <= 1)
            self.assertEqual(hits, expected)
        self.assertLess(total_visited, 15 * len(words))

    def test_r5_true_damerau_triangle_inequality_and_guards(self):
        # True Damerau-Levenshtein satisfies triangle inequality: dl("ca","abc") == 2 <= 1+1
        self.assertEqual(damerau_levenshtein("ca", "abc"), 2)
        tree = BKTree(damerau_levenshtein)
        tree.insert("ca")
        tree.insert("ac")
        hits, _ = tree.query("abc", 1)
        self.assertEqual(hits, [(1, "ac")])
        # Reject float metrics
        bad_tree = BKTree(lambda a, b: 1.5 if a != b else 0)
        bad_tree.insert("a")
        with self.assertRaises(ValueError):
            bad_tree.insert("b")
        # Safe sort on heterogeneous types
        ht = BKTree(lambda a, b: 0 if a == b else 1)
        ht.insert("a"); ht.insert(1)
        h, _ = ht.query("z", 1)
        self.assertEqual(len(h), 2)


if __name__ == "__main__":
    unittest.main()

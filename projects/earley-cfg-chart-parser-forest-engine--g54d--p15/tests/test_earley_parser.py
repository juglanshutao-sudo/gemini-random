import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from earley_parser import EarleyParser


class TestEarleyParser(unittest.TestCase):
    def test_left_recursive_arithmetic(self):
        g = {
            "E": [("E", "+", "T"), ("T",)],
            "T": [("T", "*", "F"), ("F",)],
            "F": [("(", "E", ")"), ("n",)],
        }
        p = EarleyParser(g, "E")
        self.assertTrue(p.parse(["n", "+", "n", "*", "(", "n", "+", "n", ")"])[0])
        self.assertFalse(p.parse(["n", "+", "*", "n"])[0])
        self.assertEqual(p.count_trees(["n", "+", "n", "*", "n"]), 1)

    def test_ambiguous_catalan_counts(self):
        ambig = {"E": [("E", "+", "E"), ("n",)]}
        p = EarleyParser(ambig, "E")
        # Catalan numbers C0=1, C1=1, C2=2, C3=5, C4=14
        expected = [1, 1, 2, 5, 14]
        for k, exp in enumerate(expected, 1):
            toks = ["n"] + [x for _ in range(k - 1) for x in ("+", "n")]
            self.assertEqual(p.count_trees(toks), exp)

    def test_epsilon_nullable_grammar(self):
        g = {"S": [("A", "b")], "A": [("a", "A"), ()]}
        p = EarleyParser(g, "S")
        self.assertTrue(p.parse(["b"])[0])
        self.assertTrue(p.parse(["a", "a", "b"])[0])
        self.assertFalse(p.parse(["a", "a"])[0])


if __name__ == "__main__":
    unittest.main()

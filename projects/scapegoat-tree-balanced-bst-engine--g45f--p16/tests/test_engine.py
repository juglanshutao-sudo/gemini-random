import random
import unittest
from src.engine import ScapegoatTree


class TestScapegoatTree(unittest.TestCase):
    def test_insert_delete_range_and_rebuilds(self):
        tree: ScapegoatTree[int, int] = ScapegoatTree(alpha=0.7)
        # Sequential insert forces multiple scapegoat rebuilds
        for i in range(200):
            tree.insert(i, i * 10)
        self.assertEqual(len(tree), 200)
        self.assertGreater(tree.rebuilds, 0)
        tree.verify_invariants()
        self.assertEqual(tree.range_query(10, 14), [(i, i * 10) for i in range(10, 15)])

        rng = random.Random(4516)
        keys = list(range(200))
        rng.shuffle(keys)
        for k in keys[:150]:
            self.assertTrue(tree.delete(k))
        self.assertEqual(len(tree), 50)
        tree.verify_invariants()
        self.assertFalse(tree.delete(9999))

    def test_invalid_alpha_and_invariant_detection(self):
        with self.assertRaises(ValueError):
            ScapegoatTree(alpha=0.5)
        with self.assertRaises(ValueError):
            ScapegoatTree(alpha=1.0)
        t: ScapegoatTree[int, str] = ScapegoatTree(0.75)
        t.insert(5, "a")
        t.insert(2, "b")
        t._root.left.key = 99  # corrupt BST order
        with self.assertRaises(ValueError):
            t.verify_invariants()


if __name__ == "__main__":
    unittest.main()

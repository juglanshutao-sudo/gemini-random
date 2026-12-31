"""Unit tests for P16 AA-Tree Balanced BST Engine."""
import random
import unittest

from src.engine import AATree


class TestAATree(unittest.TestCase):
    def test_insert_delete_and_invariants(self):
        tree = AATree()
        rng = random.Random(4416)
        keys = list(range(200))
        rng.shuffle(keys)
        for k in keys:
            tree.insert(k, k * 10)
            self.assertTrue(tree.verify_invariants())
        self.assertEqual(len(tree), 200)
        self.assertEqual(tree.get(42), 420)
        self.assertEqual(tree.predecessor(42), 41)
        self.assertEqual(tree.successor(42), 43)
        self.assertEqual(tree.range_query(10, 13), [(10, 100), (11, 110), (12, 120), (13, 130)])

        # Overwrite existing key
        tree.insert(42, 999)
        self.assertEqual(len(tree), 200)
        self.assertEqual(tree.get(42), 999)

        # Delete half in random order
        rng.shuffle(keys)
        for k in keys[:120]:
            self.assertTrue(tree.delete(k))
            self.assertNotIn(k, tree)
            self.assertTrue(tree.verify_invariants())
        self.assertFalse(tree.delete(keys[0]))
        self.assertEqual(len(tree), 80)


if __name__ == "__main__":
    unittest.main()

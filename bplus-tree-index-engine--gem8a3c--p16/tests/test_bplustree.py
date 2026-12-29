import random
import unittest
from bplustree import BPlusTree

class TestBPlusTree(unittest.TestCase):
    def test_randomized_put_get_range_delete_differential(self):
        for order in (3, 4, 5):
            tree = BPlusTree(order=order)
            ref = {}
            rng = random.Random(100 + order)
            keys = list(range(120))
            rng.shuffle(keys)
            for k in keys:
                tree.put(k, f"v{k}")
                ref[k] = f"v{k}"
                tree.verify_invariants()
            for k in keys:
                self.assertEqual(tree.get(k), ref[k])
            self.assertEqual(tree.range_query(20, 45), [(k, ref[k]) for k in range(20, 46)])
            # Delete 80 random keys
            rng.shuffle(keys)
            for k in keys[:80]:
                self.assertTrue(tree.delete(k))
                del ref[k]
                tree.verify_invariants()
            self.assertFalse(tree.delete(9999))
            for k in range(120):
                self.assertEqual(tree.get(k), ref.get(k))

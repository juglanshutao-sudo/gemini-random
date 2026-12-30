import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bplus_tree import BPlusTree


class TestBPlusTree(unittest.TestCase):
    def test_insert_delete_range_and_leaf_chain_integrity(self):
        rng = random.Random(7)
        tree = BPlusTree(order=4)
        keys = list(range(80))
        rng.shuffle(keys)
        for k in keys:
            tree.insert(k, k * 2)
        self.assertTrue(tree.check_invariants())
        self.assertEqual(tree.range_scan(20, 25), [(k, k * 2) for k in range(20, 26)])
        self.assertTrue(tree.delete(22))
        self.assertFalse(tree.delete(999))
        self.assertIsNone(tree.get(22))
        self.assertTrue(tree.check_invariants())
        # Corrupt leaf chain and confirm check_invariants catches it
        left = tree.root
        while not left.is_leaf:
            left = left.vals[0]
        left.next = None
        self.assertFalse(tree.check_invariants())


if __name__ == "__main__":
    unittest.main()

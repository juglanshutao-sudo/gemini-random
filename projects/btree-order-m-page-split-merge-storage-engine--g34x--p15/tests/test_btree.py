import os
import random
import tempfile
import unittest
from src.btree_engine import BTreeEngine, BTreeNode


class TestBTreeEngine(unittest.TestCase):
    def test_insert_delete_none_value_and_invariants(self):
        bt = BTreeEngine(min_degree=3)
        keys = list(range(1, 201))
        random.Random(42).shuffle(keys)
        for k in keys:
            bt.put(k, None if k == 77 else f"val-{k}")
        bt.verify_invariants()
        self.assertTrue(bt.contains(77))
        self.assertTrue(bt.delete(77))  # R5 P0 regression: deleting None-valued key
        self.assertFalse(bt.contains(77))
        for k in keys[:100]:
            if k != 77:
                self.assertTrue(bt.delete(k))
        bt.verify_invariants()

    def test_corrupted_subtree_rejected_by_verify_invariants(self):
        # R5 P0 regression: strict subtree lower bound & duplicate check
        bt = BTreeEngine(min_degree=2)
        bt.root = BTreeNode(leaf=False)
        bt.root.keys = [10]; bt.root.values = ["r"]
        left = BTreeNode(leaf=True); left.keys = [1, 5]; left.values = ["a", "b"]
        right = BTreeNode(leaf=True); right.keys = [5, 10, 20]; right.values = ["x", "y", "z"]
        bt.root.children = [left, right]
        with self.assertRaises(AssertionError):
            bt.verify_invariants()

    def test_wal_corruption_tolerance_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as td:
            wal = os.path.join(td, "tree.wal")
            bt1 = BTreeEngine(min_degree=2, wal_path=wal)
            for k in range(30):
                bt1.put(k, k * 10)
            bt1.delete(15)
            bt1.checkpoint()
            # Append truncated torn tail
            with open(wal, "a", encoding="utf-8") as f:
                f.write('deadbeef|{"op":"PUT","k":999')
            bt2 = BTreeEngine(min_degree=2, wal_path=wal)
            bt2.verify_invariants()
            self.assertIsNone(bt2.get(15))
            self.assertEqual(bt2.get(29), 290)
            self.assertFalse(bt2.contains(999))


if __name__ == "__main__":
    unittest.main()

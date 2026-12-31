import os
import random
import tempfile
import unittest
from src.btree_engine import BTreeEngine


class TestBTreeEngine(unittest.TestCase):
    def test_insert_delete_range_and_invariants(self):
        bt = BTreeEngine(min_degree=3)
        keys = list(range(1, 201))
        random.Random(42).shuffle(keys)
        for k in keys:
            bt.put(k, f"val-{k}")
        bt.verify_invariants()
        self.assertEqual(bt.get(77), "val-77")
        self.assertEqual(len(bt.range_scan(50, 75)), 26)
        # Delete half
        for k in keys[:100]:
            self.assertTrue(bt.delete(k))
        bt.verify_invariants()
        for k in keys[:100]:
            self.assertIsNone(bt.get(k))
        for k in keys[100:]:
            self.assertEqual(bt.get(k), f"val-{k}")

    def test_wal_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            wal = os.path.join(td, "tree.wal")
            bt1 = BTreeEngine(min_degree=2, wal_path=wal)
            for k in range(40):
                bt1.put(k, k * 10)
            bt1.delete(15)
            bt2 = BTreeEngine(min_degree=2, wal_path=wal)
            bt2.verify_invariants()
            self.assertIsNone(bt2.get(15))
            self.assertEqual(bt2.get(39), 390)


if __name__ == "__main__":
    unittest.main()

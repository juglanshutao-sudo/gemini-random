import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bplustree import PagedBPlusTree


class TestBPlusTree(unittest.TestCase):
    def test_insert_range_delete_rebalance_and_wal_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "idx.json"
            t = PagedBPlusTree(order=4, db_path=db)
            for i in range(1, 30):
                t.put(i, f"v{i}")
            self.assertEqual(t.get(15), "v15")
            self.assertEqual(len(t.range_query(10, 19)), 10)
            for i in range(1, 15):
                self.assertTrue(t.delete(i))
            # V2 fix (R5 #16): zero empty leaves after bulk delete
            self.assertEqual(t.count_empty_leaves(), 0)
            t.flush()
            # Unflushed WAL write after checkpoint
            t.put(99, "wal_recovered")
            # Reload with different constructor order -> must restore persisted order=4 & replay WAL
            t2 = PagedBPlusTree(order=6, db_path=db)
            self.assertEqual(t2.order, 4)
            self.assertIsNone(t2.get(5))
            self.assertEqual(t2.get(20), "v20")
            self.assertEqual(t2.get(99), "wal_recovered")


if __name__ == "__main__":
    unittest.main()

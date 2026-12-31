import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bplustree import PagedBPlusTree


class TestBPlusTree(unittest.TestCase):
    def test_insert_range_delete_and_persist(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "index.bpt"
            t = PagedBPlusTree(order=4, db_path=str(db))
            for k in range(50, 0, -1):
                t.put(k, f"v{k}")
            t.put(25, "updated")
            self.assertEqual(t.get(25), "updated")
            self.assertEqual(t.range_scan(10, 14), [(10, "v10"), (11, "v11"), (12, "v12"), (13, "v13"), (14, "v14")])
            self.assertTrue(t.delete(12))
            self.assertIsNone(t.get(12))
            t.flush()

            t2 = PagedBPlusTree(order=4, db_path=str(db))
            self.assertEqual(t2.get(25), "updated")
            self.assertIsNone(t2.get(12))
            self.assertEqual(len(t2.range_scan(1, 50)), 49)


if __name__ == "__main__":
    unittest.main()

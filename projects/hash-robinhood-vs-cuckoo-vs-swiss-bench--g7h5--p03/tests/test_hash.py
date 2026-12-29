import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import LinearProbingTable, RobinHoodTable, Cuckoo4WayTable, SwissTableSim

class TestHashTables(unittest.TestCase):
    def test_insert_lookup_delete_and_duplicates(self):
        for cls in (LinearProbingTable, RobinHoodTable, Cuckoo4WayTable, SwissTableSim):
            t = cls(256, seed=42)
            for k in range(200):
                self.assertTrue(t.insert(k))
            for k in range(50):
                self.assertTrue(t.insert(k))  # duplicate idempotent
            for k in range(0, 200, 2):
                self.assertTrue(t.delete(k))
            for k in range(200):
                found, lines = t.lookup_cache_lines(k)
                self.assertEqual(found, (k % 2 == 1))
                self.assertGreaterEqual(lines, 1)

    def test_robinhood_full_table_no_corruption(self):
        t = RobinHoodTable(16, seed=1)
        for k in range(16):
            self.assertTrue(t.insert(k))
        self.assertFalse(t.insert(999))
        for k in range(16):
            self.assertTrue(t.lookup_cache_lines(k)[0])

if __name__ == "__main__":
    unittest.main()

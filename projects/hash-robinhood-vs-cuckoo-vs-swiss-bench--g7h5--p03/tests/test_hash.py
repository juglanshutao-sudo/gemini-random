import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import LinearProbingTable, RobinHoodTable, Cuckoo4WayTable, SwissTableSim

class TestHashTables(unittest.TestCase):
    def test_insert_lookup_delete_all(self):
        for cls in (LinearProbingTable, RobinHoodTable, Cuckoo4WayTable, SwissTableSim):
            t = cls(256, seed=42)
            for k in range(200):
                self.assertTrue(t.insert(k))
            for k in range(200):
                found, _ = t.lookup_probes(k)
                self.assertTrue(found)
            for k in range(0, 200, 2):
                self.assertTrue(t.delete(k))
            for k in range(200):
                found, _ = t.lookup_probes(k)
                self.assertEqual(found, (k % 2 == 1))

if __name__ == "__main__":
    unittest.main()

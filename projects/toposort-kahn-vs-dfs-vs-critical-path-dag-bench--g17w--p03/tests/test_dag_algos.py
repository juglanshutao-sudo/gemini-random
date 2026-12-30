import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from dag_algos import kahn_toposort, dfs_toposort, pert_critical_path, is_valid_topological_order


class TestDagAlgos(unittest.TestCase):
    def test_valid_dag_and_pert_critical_path(self):
        # 0 -> 1 (dur 3), 0 -> 2 (dur 1), 1 -> 3 (dur 2), 2 -> 3 (dur 2); dur=[2,3,1,4]
        adj = [[1, 2], [3], [3], []]
        dur = [2.0, 3.0, 1.0, 4.0]
        ok = kahn_toposort(4, adj)
        od = dfs_toposort(4, adj)
        self.assertTrue(is_valid_topological_order(4, adj, ok))
        self.assertTrue(is_valid_topological_order(4, adj, od))
        cp = pert_critical_path(4, adj, dur)
        self.assertAlmostEqual(cp["makespan"], 9.0)
        self.assertEqual(cp["critical_nodes"], [0, 1, 3])
        self.assertAlmostEqual(cp["slack"][2], 2.0)

    def test_cycle_detected_by_all(self):
        adj = [[1], [2], [0]]
        self.assertIsNone(kahn_toposort(3, adj))
        self.assertIsNone(dfs_toposort(3, adj))
        self.assertIsNone(pert_critical_path(3, adj, [1.0, 1.0, 1.0]))


if __name__ == "__main__":
    unittest.main()

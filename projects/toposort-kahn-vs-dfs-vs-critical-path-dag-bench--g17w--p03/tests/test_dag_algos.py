import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dag_algos import (
    dfs_toposort,
    graphlib_toposort,
    is_valid_topological_order,
    kahn_toposort,
    pert_critical_path,
)


class TestDagAlgosV2(unittest.TestCase):
    def test_valid_dag_and_pert_critical_path(self):
        adj = [[1, 2], [3], [3], []]
        dur = [2.0, 5.0, 1.0, 3.0]
        for fn in (kahn_toposort, dfs_toposort, graphlib_toposort):
            self.assertTrue(is_valid_topological_order(4, adj, fn(4, adj)))
        res = pert_critical_path(4, adj, dur)
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["makespan"], 10.0)
        self.assertEqual(res["critical_nodes"], [0, 1, 3])

    def test_cycle_and_self_loop_detected(self):
        for fn in (kahn_toposort, dfs_toposort, graphlib_toposort):
            self.assertIsNone(fn(3, [[1], [2], [0]]))
            self.assertIsNone(fn(1, [[0]]))

    def test_scale_relative_slack_and_input_validation(self):
        adj = [[1], [2], []]
        res_big = pert_critical_path(3, adj, [1e12, 2e12, 3e12])
        self.assertEqual(res_big["critical_nodes"], [0, 1, 2])
        with self.assertRaises(ValueError):
            kahn_toposort(2, [[-1], []])
        with self.assertRaises(ValueError):
            pert_critical_path(2, [[1], []], [-1.0, 2.0])


if __name__ == "__main__":
    unittest.main()

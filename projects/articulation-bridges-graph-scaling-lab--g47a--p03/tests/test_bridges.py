import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from bridges_algos import (
    naive_edge_removal_bridges,
    schmidt_chain_bridges,
    tarjan_iterative,
    tarjan_recursive,
)


class TestBridgesAlgos(unittest.TestCase):
    def test_two_triangles_with_bridge(self):
        # 0-1-2-0 connected via bridge (2,3) to 3-4-5-3
        adj = [[1, 2], [0, 2], [0, 1, 3], [2, 4, 5], [3, 5], [3, 4]]
        aps_r, br_r = tarjan_recursive(6, adj)
        aps_i, br_i = tarjan_iterative(6, adj)
        br_s = schmidt_chain_bridges(6, adj)
        br_n = naive_edge_removal_bridges(6, adj)
        self.assertEqual(aps_r, {2, 3})
        self.assertEqual(aps_i, {2, 3})
        self.assertEqual(br_r, {(2, 3)})
        self.assertEqual(br_i, {(2, 3)})
        self.assertEqual(br_s, {(2, 3)})
        self.assertEqual(br_n, {(2, 3)})

    def test_disconnected_and_tree(self):
        # Tree 0-1-2 plus isolated edge 3-4
        adj = [[1], [0, 2], [1], [4], [3]]
        aps_r, br_r = tarjan_recursive(5, adj)
        aps_i, br_i = tarjan_iterative(5, adj)
        br_s = schmidt_chain_bridges(5, adj)
        br_n = naive_edge_removal_bridges(5, adj)
        self.assertEqual(aps_r, {1})
        self.assertEqual(aps_i, {1})
        expected_br = {(0, 1), (1, 2), (3, 4)}
        self.assertEqual(br_r, expected_br)
        self.assertEqual(br_i, expected_br)
        self.assertEqual(br_s, expected_br)
        self.assertEqual(br_n, expected_br)

    def test_deep_chain_iterative_safety(self):
        n = 1500
        adj = [[] for _ in range(n)]
        for i in range(n - 1):
            adj[i].append(i + 1)
            adj[i + 1].append(i)
        aps_i, br_i = tarjan_iterative(n, adj)
        br_s = schmidt_chain_bridges(n, adj)
        self.assertEqual(len(br_i), n - 1)
        self.assertEqual(br_s, br_i)
        self.assertEqual(len(aps_i), n - 2)


if __name__ == "__main__":
    unittest.main()

import unittest
import random
from src.core import UndirectedFlowGraph, GomoryHuTree


class TestGomoryHuTree(unittest.TestCase):
    def test_all_pairs_exact_against_direct_maxflow(self):
        rng = random.Random(4316)
        n = 10
        g = UndirectedFlowGraph(n)
        for u in range(n):
            for v in range(u + 1, n):
                if rng.random() < 0.45:
                    g.add_edge(u, v, rng.randint(1, 20))
        tree = GomoryHuTree(g)
        for u in range(n):
            for v in range(u + 1, n):
                direct, _ = g.max_flow_min_cut(u, v)
                self.assertEqual(tree.min_cut(u, v), direct, f"mismatch on pair ({u},{v})")

    def test_disconnected_graph_and_validation(self):
        g = UndirectedFlowGraph(4)
        g.add_edge(0, 1, 5)
        g.add_edge(2, 3, 7)
        tree = GomoryHuTree(g)
        self.assertEqual(tree.min_cut(0, 1), 5)
        self.assertEqual(tree.min_cut(2, 3), 7)
        self.assertEqual(tree.min_cut(0, 3), 0)
        with self.assertRaises(ValueError):
            UndirectedFlowGraph(0)
        with self.assertRaises(TypeError):
            g.add_edge(0, 1, True)


    def test_v2_cut_partition_and_bounds(self):
        g = UndirectedFlowGraph(5)
        for u, v, w in [(0, 1, 10), (1, 2, 3), (2, 3, 8), (3, 4, 8), (0, 2, 2)]:
            g.add_edge(u, v, w)
        tree = GomoryHuTree(g)
        val, s_side, t_side = tree.cut_partition(0, 4)
        # Verify induced graph cut capacity equals tree min_cut value
        cap_sum = sum(w for u in s_side for v, w in g.cap[u].items() if v in t_side)
        self.assertEqual(cap_sum, val)
        self.assertEqual(val, tree.min_cut(0, 4))
        with self.assertRaises(TypeError):
            tree.min_cut(True, 1)

if __name__ == "__main__":
    unittest.main()

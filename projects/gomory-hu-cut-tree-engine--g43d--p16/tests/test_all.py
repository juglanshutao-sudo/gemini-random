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


if __name__ == "__main__":
    unittest.main()

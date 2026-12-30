import random
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from maxflow_algos import cut_capacity, dinic, edmonds_karp, push_relabel


class TestMaxFlowAlgos(unittest.TestCase):
    def test_classic_clrs_graph(self):
        edges = [
            (0, 1, 16), (0, 2, 13), (1, 2, 10), (2, 1, 4),
            (1, 3, 12), (3, 2, 9), (2, 4, 14), (4, 3, 7),
            (3, 5, 20), (4, 5, 4),
        ]
        for fn in [edmonds_karp, dinic, push_relabel]:
            f, s_side = fn(6, edges, 0, 5)
            self.assertEqual(f, 23)
            self.assertEqual(cut_capacity(edges, s_side), 23)

    def test_random_graphs_parity(self):
        for seed in range(5):
            rng = random.Random(seed)
            n = 25
            edges = [(u, v, rng.randint(1, 20)) for u in range(n) for v in range(n) if u != v and rng.random() < 0.25]
            f1, c1 = edmonds_karp(n, edges, 0, n - 1)
            f2, c2 = dinic(n, edges, 0, n - 1)
            f3, c3 = push_relabel(n, edges, 0, n - 1)
            self.assertEqual(f1, f2)
            self.assertEqual(f2, f3)
            self.assertEqual(cut_capacity(edges, c1), f1)
            self.assertEqual(cut_capacity(edges, c2), f2)
            self.assertEqual(cut_capacity(edges, c3), f3)

    def test_dinic_long_chain_no_recursion_error(self):
        n = 1500
        edges = [(i, i + 1, 7) for i in range(n - 1)]
        f, s_side = dinic(n, edges, 0, n - 1)
        self.assertEqual(f, 7)
        self.assertEqual(cut_capacity(edges, s_side), 7)

    def test_huge_capacity_no_overflow_cap(self):
        big = 10**25
        edges = [(0, 1, big), (1, 2, big)]
        for fn in [edmonds_karp, dinic, push_relabel]:
            f, s_side = fn(3, edges, 0, 2)
            self.assertEqual(f, big)
            self.assertEqual(cut_capacity(edges, s_side), big)

    def test_negative_capacity_raises(self):
        for fn in [edmonds_karp, dinic, push_relabel]:
            with self.assertRaises(ValueError):
                fn(3, [(0, 1, -5), (1, 2, 5)], 0, 2)

    def test_disconnected_and_empty(self):
        for fn in [edmonds_karp, dinic, push_relabel]:
            self.assertEqual(fn(0, [], 0, 0)[0], 0)
            self.assertEqual(fn(4, [(0, 1, 5), (2, 3, 5)], 0, 3)[0], 0)


if __name__ == "__main__":
    unittest.main()

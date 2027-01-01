import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from maxflow_algos import edmonds_karp, dinic, push_relabel_fifo, capacity_scaling


class TestMaxFlow(unittest.TestCase):
    def test_classic_clrs_network(self):
        edges = [
            (0, 1, 16), (0, 2, 13), (1, 2, 10), (2, 1, 4),
            (1, 3, 12), (3, 2, 9), (2, 4, 14), (4, 3, 7),
            (3, 5, 20), (4, 5, 4),
        ]
        for fn in (edmonds_karp, dinic, push_relabel_fifo, capacity_scaling):
            self.assertEqual(fn(6, edges, 0, 5), 23)

    def test_r1_deep_chain_and_huge_capacity_and_validation(self):
        # 1200-node deep chain must not RecursionError in Dinic
        chain = [(i, i + 1, 7) for i in range(1199)]
        self.assertEqual(dinic(1200, chain, 0, 1199), 7)
        # Capacity > 10**18 must finish in 1 pass
        for fn in (edmonds_karp, dinic, push_relabel_fifo, capacity_scaling):
            self.assertEqual(fn(2, [(0, 1, 10**22)], 0, 1), 10**22)
            with self.assertRaises(ValueError):
                fn(2, [(0, 1, -5)], 0, 0)
            with self.assertRaises(ValueError):
                fn(2, [(0, 1, 5.5)], 0, 1)

    def test_random_networks_exact_parity(self):
        rng = random.Random(123)
        for _ in range(6):
            n = 24
            edges = [(u, rng.randint(1, n - 1), rng.randint(1, 500)) for u in range(n - 1) for _ in range(4)]
            vals = [fn(n, edges, 0, n - 1) for fn in (edmonds_karp, dinic, push_relabel_fifo, capacity_scaling)]
            self.assertEqual(len(set(vals)), 1)


if __name__ == "__main__":
    unittest.main()

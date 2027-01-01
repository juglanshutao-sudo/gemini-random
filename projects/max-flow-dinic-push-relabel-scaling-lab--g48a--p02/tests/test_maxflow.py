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

    def test_random_networks_exact_parity(self):
        rng = random.Random(123)
        for _ in range(8):
            n = 24
            edges = []
            for u in range(n - 1):
                for _ in range(4):
                    v = rng.randint(1, n - 1)
                    if v != u:
                        edges.append((u, v, rng.randint(1, 500)))
            vals = [fn(n, edges, 0, n - 1) for fn in (edmonds_karp, dinic, push_relabel_fifo, capacity_scaling)]
            self.assertEqual(len(set(vals)), 1)

    def test_negative_capacity_raises(self):
        with self.assertRaises(ValueError):
            dinic(2, [(0, 1, -5)], 0, 1)


if __name__ == "__main__":
    unittest.main()

import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from apsp_algos import floyd_warshall, johnson_apsp, repeated_dijkstra, repeated_bellman_ford


class TestAPSP(unittest.TestCase):
    def test_non_negative_all_four_match(self):
        rng = random.Random(42)
        n = 18
        adj = [[] for _ in range(n)]
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.25:
                    adj[u].append((v, rng.randint(1, 20)))
        fw = floyd_warshall(n, adj)
        self.assertEqual(fw, johnson_apsp(n, adj))
        self.assertEqual(fw, repeated_dijkstra(n, adj))
        self.assertEqual(fw, repeated_bellman_ford(n, adj))

    def test_negative_edges_and_cycles(self):
        adj = [[(1, 4), (2, 5)], [(2, -3), (3, 6)], [(3, 2)], [(4, -1)], []]
        fw = floyd_warshall(5, adj)
        self.assertEqual(fw, johnson_apsp(5, adj))
        self.assertEqual(fw, repeated_bellman_ford(5, adj))
        self.assertEqual(fw[0][4], 2.0)
        with self.assertRaises(ValueError):
            repeated_dijkstra(5, adj)
        cyc = [[(1, 1)], [(2, -3)], [(0, 1)]]
        for fn in (floyd_warshall, johnson_apsp, repeated_bellman_ford):
            with self.assertRaises(ValueError):
                fn(3, cyc)

    def test_r1_nonfinite_and_negative_n_rejected(self):
        for fn in (floyd_warshall, johnson_apsp, repeated_dijkstra, repeated_bellman_ford):
            with self.assertRaises(ValueError):
                fn(-1, [])
            with self.assertRaises(ValueError):
                fn(2, [[(1, float("nan"))], []])
            with self.assertRaises(ValueError):
                fn(2, [[(1, float("-inf"))], []])


if __name__ == "__main__":
    unittest.main()

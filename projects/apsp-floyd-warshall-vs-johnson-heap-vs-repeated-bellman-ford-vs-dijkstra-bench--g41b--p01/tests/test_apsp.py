import math
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from apsp import (
    floyd_warshall,
    floyd_warshall_py,
    johnson_apsp,
    make_directed_graph,
    repeated_bellman_ford,
    repeated_dijkstra,
)


class TestAPSP(unittest.TestCase):
    def test_all_four_agree_nonnegative(self):
        edges, adj = make_directed_graph(22, 0.25, seed=7, allow_negative=False)
        d1 = floyd_warshall(22, edges)
        d1p = floyd_warshall_py(22, edges)
        d2 = johnson_apsp(22, edges)
        d3 = repeated_dijkstra(22, adj)
        d4 = repeated_bellman_ford(22, edges)
        self.assertTrue(np.allclose(d1, d1p, atol=1e-9))
        self.assertTrue(np.allclose(d1, d2, atol=1e-9))
        self.assertTrue(np.allclose(d1, d3, atol=1e-9))
        self.assertTrue(np.allclose(d1, d4, atol=1e-9))

    def test_negative_edges_without_cycle(self):
        edges, adj = make_directed_graph(18, 0.22, seed=9, allow_negative=True)
        d1 = floyd_warshall_py(18, edges)
        d2 = johnson_apsp(18, edges)
        d4 = repeated_bellman_ford(18, edges)
        self.assertTrue(np.allclose(d1, d2, atol=1e-9))
        self.assertTrue(np.allclose(d1, d4, atol=1e-9))
        if any(w < 0 for _, _, w in edges):
            with self.assertRaises(ValueError):
                repeated_dijkstra(18, adj)

    def test_negative_cycle_and_tiny_cycle_no_hang(self):
        # Tiny negative cycle (-5e-10) that previously hung johnson_apsp
        tiny_cyc = [(0, 1, 1.0), (1, 0, -1.0 - 5e-10)]
        for fn in (floyd_warshall, floyd_warshall_py, johnson_apsp, repeated_bellman_ford):
            with self.assertRaises(ValueError):
                fn(2, tiny_cyc)
        neg3 = [(0, 1, 1.0), (1, 2, -2.0), (2, 0, 0.5)]
        for fn in (floyd_warshall, floyd_warshall_py, johnson_apsp, repeated_bellman_ford):
            with self.assertRaises(ValueError):
                fn(3, neg3)

    def test_disconnected_empty_singleton_parallel(self):
        # n=0 and n=1
        for fn in (floyd_warshall, floyd_warshall_py, johnson_apsp, repeated_bellman_ford):
            self.assertEqual(fn(0, []).shape, (0, 0))
            self.assertEqual(fn(1, []).shape, (1, 1))
        # Disconnected + parallel edges
        edges = [(0, 1, 5.0), (0, 1, 2.0), (2, 3, 1.5)]
        d1 = floyd_warshall_py(4, edges)
        d2 = johnson_apsp(4, edges)
        d4 = repeated_bellman_ford(4, edges)
        self.assertAlmostEqual(d1[0, 1], 2.0)
        self.assertTrue(math.isinf(d1[0, 2]))
        self.assertTrue(np.array_equal(np.isinf(d1), np.isinf(d2)))
        self.assertTrue(np.allclose(d1[np.isfinite(d1)], d2[np.isfinite(d2)]))
        self.assertTrue(np.allclose(d1[np.isfinite(d1)], d4[np.isfinite(d4)]))


if __name__ == "__main__":
    unittest.main()

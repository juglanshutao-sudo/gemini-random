import math
import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mst_algos import (
    kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst,
    edges_to_adj, edges_to_matrix, make_dense_graph, make_sparse_graph
)


class TestMSTAlgos(unittest.TestCase):
    def test_all_four_agree_on_dense_and_sparse(self):
        edges, adj, mat = make_dense_graph(35, seed=7)
        wk, uk = kruskal_mst(35, edges)
        wp, up = prim_heap_mst(35, adj)
        wd, ud = prim_dense_mst(35, mat)
        wb, ub = boruvka_mst(35, edges)
        self.assertEqual((uk, up, ud, ub), (34, 34, 34, 34))
        self.assertAlmostEqual(wk, wp, places=6)
        self.assertAlmostEqual(wk, wd, places=6)
        self.assertAlmostEqual(wk, wb, places=6)

        es, as_ = make_sparse_graph(40, avg_deg=6, seed=11)
        self.assertAlmostEqual(kruskal_mst(40, es)[0], prim_heap_mst(40, as_)[0], places=6)
        self.assertAlmostEqual(kruskal_mst(40, es)[0], boruvka_mst(40, es)[0], places=6)

    def test_empty_singleton_disconnected_and_negative_weights(self):
        # Empty & singleton
        for n in (0, 1):
            self.assertEqual(kruskal_mst(n, []), (0.0, 0))
            self.assertEqual(prim_heap_mst(n, [[] for _ in range(n)]), (0.0, 0))
            self.assertEqual(prim_dense_mst(n, np.full((n, n), math.inf)), (0.0, 0))
            self.assertEqual(boruvka_mst(n, []), (0.0, 0))

        # Disconnected 2-component graph + negative weight
        edges = [(0, 1, -2.5), (1, 2, 1.0), (0, 2, 3.0), (3, 4, 4.0)]
        adj = edges_to_adj(5, edges)
        mat = edges_to_matrix(5, edges)
        for fn, arg in [(kruskal_mst, edges), (prim_heap_mst, adj), (prim_dense_mst, mat), (boruvka_mst, edges)]:
            w, u = fn(5, arg)
            self.assertEqual(u, 3)
            self.assertAlmostEqual(w, 2.5, places=6)

    def test_equal_weight_k4_all_four(self):
        edges = [(i, j, 1.0) for i in range(4) for j in range(i + 1, 4)]
        adj = edges_to_adj(4, edges)
        mat = edges_to_matrix(4, edges)
        for fn, arg in [(kruskal_mst, edges), (prim_heap_mst, adj), (prim_dense_mst, mat), (boruvka_mst, edges)]:
            w, u = fn(4, arg)
            self.assertEqual(u, 3)
            self.assertAlmostEqual(w, 3.0, places=6)


if __name__ == "__main__":
    unittest.main()

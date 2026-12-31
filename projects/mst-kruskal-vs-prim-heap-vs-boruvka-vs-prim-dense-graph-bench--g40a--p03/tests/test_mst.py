import unittest
from src.mst_algorithms import make_connected_graph, mst_kruskal, mst_prim_heap, mst_boruvka, mst_prim_dense


class TestMSTAlgorithms(unittest.TestCase):
    def test_all_four_mst_weights_match(self):
        for dens in (0.08, 0.65):
            edges, adj = make_connected_graph(45, density=dens, seed=3)
            w_k = mst_kruskal(45, edges)
            w_ph = mst_prim_heap(45, adj)
            w_b = mst_boruvka(45, edges)
            w_pd = mst_prim_dense(45, adj)
            self.assertAlmostEqual(w_k, w_ph, places=7)
            self.assertAlmostEqual(w_k, w_b, places=7)
            self.assertAlmostEqual(w_k, w_pd, places=7)

    def test_large_edge_weights(self):
        edges = [(1e19, 0, 1), (2e19, 1, 2)]
        adj = [[(1, 1e19)], [(0, 1e19), (2, 2e19)], [(1, 2e19)]]
        self.assertEqual(mst_prim_dense(3, adj), mst_kruskal(3, edges))
        self.assertEqual(mst_boruvka(3, edges), mst_prim_heap(3, adj))

    def test_empty_graph(self):
        for fn, arg in [(mst_kruskal, []), (mst_boruvka, []), (mst_prim_heap, []), (mst_prim_dense, [])]:
            self.assertEqual(fn(0, arg), 0.0)

    def test_disconnected_graph_raises(self):
        edges = [(1.0, 0, 1), (2.0, 2, 3)]
        adj = [[(1, 1.0)], [(0, 1.0)], [(3, 2.0)], [(2, 2.0)]]
        for fn, arg in [(mst_kruskal, edges), (mst_boruvka, edges), (mst_prim_heap, adj), (mst_prim_dense, adj)]:
            with self.assertRaises(ValueError):
                fn(4, arg)


if __name__ == "__main__":
    unittest.main()

import unittest
from src.mst_algorithms import make_connected_graph, mst_kruskal, mst_prim_heap, mst_boruvka, mst_prim_dense


class TestMST(unittest.TestCase):
    def test_exact_weight_agreement(self):
        for dens in (0.05, 0.4, 0.9):
            n, edges, adj = make_connected_graph(60, density=dens, seed=1)
            w_k = mst_kruskal(n, edges)
            self.assertAlmostEqual(mst_prim_heap(n, adj), w_k, places=9)
            self.assertAlmostEqual(mst_boruvka(n, edges), w_k, places=9)
            self.assertAlmostEqual(mst_prim_dense(n, adj), w_k, places=9)


if __name__ == "__main__":
    unittest.main()

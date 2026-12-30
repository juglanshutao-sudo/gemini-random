import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from mst_algos import kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst, make_dense_graph


class TestMSTAlgos(unittest.TestCase):
    def test_exact_mst_agreement_and_duplicate_weight_tiebreaking(self):
        edges, adj, mat = make_dense_graph(35, seed=7)
        wk, uk = kruskal_mst(35, edges)
        wp, up = prim_heap_mst(35, adj)
        wd, ud = prim_dense_mst(35, mat)
        wb, ub = boruvka_mst(35, edges)
        self.assertEqual((uk, up, ud, ub), (34, 34, 34, 34))
        self.assertAlmostEqual(wk, wp, places=9)
        self.assertAlmostEqual(wk, wd, places=9)
        self.assertAlmostEqual(wk, wb, places=9)

        # All-equal weights test for Boruvka tie-breaking
        eq_edges = [(0, 1, 1.0), (1, 2, 1.0), (2, 0, 1.0), (2, 3, 1.0)]
        wb2, ub2 = boruvka_mst(4, eq_edges)
        self.assertEqual(ub2, 3)
        self.assertAlmostEqual(wb2, 3.0)


if __name__ == "__main__":
    unittest.main()

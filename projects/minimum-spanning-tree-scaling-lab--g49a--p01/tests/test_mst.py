import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from mst_algos import kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst


class TestMST(unittest.TestCase):
    def test_agreement_and_disconnected_forest(self):
        edges = [(0, 1, 4.0), (1, 2, 2.0), (0, 2, 5.0), (3, 4, 1.5), (1, 1, 0.1)]
        w_k, e_k = kruskal_mst(5, edges)
        for fn in (prim_heap_mst, prim_dense_mst, boruvka_mst):
            w, e = fn(5, edges)
            self.assertAlmostEqual(w, w_k, places=6)
            self.assertEqual(len(e), len(e_k))
        self.assertAlmostEqual(w_k, 7.5, places=6)

    def test_random_graphs_match(self):
        rng = random.Random(49)
        for n in (1, 8, 25):
            edges = [(rng.randrange(n), rng.randrange(n), round(rng.uniform(-5, 20), 3)) for _ in range(n * 3)] if n > 1 else []
            wk = kruskal_mst(n, edges)[0]
            for fn in (prim_heap_mst, prim_dense_mst, boruvka_mst):
                self.assertAlmostEqual(fn(n, edges)[0], wk, places=6)

    def test_validation(self):
        for fn in (kruskal_mst, prim_heap_mst, prim_dense_mst, boruvka_mst):
            with self.assertRaises(ValueError):
                fn(-1, [])
            with self.assertRaises(ValueError):
                fn(3, [(0, 1, float("nan"))])
            with self.assertRaises(ValueError):
                fn(3, [(0, 3, 1.0)])


if __name__ == "__main__":
    unittest.main()

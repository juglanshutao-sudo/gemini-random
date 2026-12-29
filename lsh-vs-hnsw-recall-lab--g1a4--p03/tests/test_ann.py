import unittest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from ann_lab import make_dataset, exact_knn, RandomHyperplaneLSH, ProductQuantizer, SimpleHNSW, evaluate_index

class TestANN(unittest.TestCase):
    def test_hnsw_high_recall_on_clustered(self):
        X, Q = make_dataset("clustered", 400, 30, 32, seed=1)
        gt_i, gt_d, _ = exact_knn(X, Q, k=10)
        hnsw = SimpleHNSW(M=12, ef_construction=40, seed=1)
        hnsw.build(X)
        res = evaluate_index("HNSW", hnsw, X, Q, gt_i, gt_d, k=10, ef=40)
        self.assertGreater(res["recall_at_10"], 0.92)
        self.assertLess(res["mean_nfe"], 250)

    def test_lsh_and_pq_valid_shapes(self):
        X, Q = make_dataset("uniform", 200, 10, 16, seed=2)
        lsh = RandomHyperplaneLSH(16, 6, 4, seed=2); lsh.build(X)
        idx, d, nfe = lsh.query(Q[0], k=5)
        self.assertEqual(len(idx), 5)
        pq = ProductQuantizer(16, 4, 8, seed=2); pq.build(X)
        idx2, d2, nfe2 = pq.query(Q[0], k=5)
        self.assertEqual(len(idx2), 5)

if __name__ == "__main__":
    unittest.main()
